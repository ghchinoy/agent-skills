#!/usr/bin/env swift
// hig-inspect.swift — Native macOS live-window & Accessibility HIG inspector.
//
// Attaches to a running macOS application via ApplicationServices (AXUIElement)
// and CoreGraphics (CGWindowListCopyWindowInfo) to audit:
//   LIVE-01  Window geometry & NSScreen visible-frame clipping
//   LIVE-02  Standard window controls (minimize/zoom/fullscreen) & toolbar chrome
//   LIVE-03  Live Menu Bar completeness, Settings... (⌘,), legacy "Preferences" copy
//   LIVE-04  Interactive controls missing VoiceOver title/description/help labels
//   LIVE-05  Undersized interactive hit targets
//   LIVE-06  Overlapping visible peer interactive controls
//
// Optional `--screenshot <dir>` captures each on-screen window via
// `/usr/sbin/screencapture -l <windowID> -x` (avoiding obsoleted
// CGWindowListCreateImage on macOS 15+) so multimodal agents can inspect
// Liquid Glass translucency, contrast, and layout visually.

import AppKit
import ApplicationServices
import CoreGraphics
import Foundation

struct Finding: Codable {
    let rule: String
    let severity: String // FAIL or WARN
    let target: String
    let message: String
    let remediation: String
}

struct WindowSummary: Codable {
    let title: String
    let frame: [Double] // [x, y, width, height] in AX top-left coordinates
    let windowID: UInt32?
    let screenshotPath: String?
    let hasToolbar: Bool
    let interactiveControls: Int
}

struct TCCPermissions: Codable {
    let accessibility: Bool
    let axTreeReadable: Bool
    let axErrorCode: Int32
    let screenRecording: Bool
    let status: String // "ok" or "not_checked_tcc_missing"
    let note: String?
}

struct InspectionReport: Codable {
    let tool: String
    let version: String
    let appName: String
    let executableName: String?
    let bundleIdentifier: String?
    let pid: Int32
    let tccPermissions: TCCPermissions
    let menuBarItems: [String]
    let windows: [WindowSummary]
    let summary: [String: Int]
    let findings: [Finding]
}

struct CLIOptions {
    var pid: pid_t?
    var appQuery: String?
    var screenshotDir: String?
    var asJSON: Bool = false
    var failOn: String = "fail"
    var maxNodes: Int = 1500
    var maxDepth: Int = 16
}

func printUsage() {
    let usage = """
    Usage:
      hig-inspect.swift (--pid <PID> | --app <Name|BundleID>) [options]

    Options:
      --pid <PID>            Attach to running macOS process ID
      --app <Name|Exec|ID>   Attach to running macOS app by localized name, executable name, or bundle ID
      --screenshot <dir>     Capture on-screen windows via /usr/sbin/screencapture into <dir>
      --json                 Emit JSON report instead of human-readable text
      --fail-on <level>      Exit non-zero on severity: fail | warn | none (default: fail)
      --max-nodes <n>        Maximum AX nodes to traverse per window (default: 1500)
      -h, --help             Show this help
    """
    print(usage)
}

func parseArgs() -> CLIOptions? {
    var opts = CLIOptions()
    let args = Array(CommandLine.arguments.dropFirst())
    var i = 0
    while i < args.count {
        switch args[i] {
        case "-h", "--help":
            printUsage()
            exit(0)
        case "--pid":
            guard i + 1 < args.count, let v = Int32(args[i + 1]) else {
                fputs("Error: --pid requires an integer PID.\n", stderr)
                return nil
            }
            opts.pid = v
            i += 2
        case "--app":
            guard i + 1 < args.count else {
                fputs("Error: --app requires an app name or bundle identifier.\n", stderr)
                return nil
            }
            opts.appQuery = args[i + 1]
            i += 2
        case "--screenshot":
            guard i + 1 < args.count else {
                fputs("Error: --screenshot requires an output directory.\n", stderr)
                return nil
            }
            opts.screenshotDir = args[i + 1]
            i += 2
        case "--json":
            opts.asJSON = true
            i += 1
        case "--fail-on":
            guard i + 1 < args.count, ["fail", "warn", "none"].contains(args[i + 1]) else {
                fputs("Error: --fail-on must be fail, warn, or none.\n", stderr)
                return nil
            }
            opts.failOn = args[i + 1]
            i += 2
        case "--max-nodes":
            guard i + 1 < args.count, let n = Int(args[i + 1]), n > 0 else {
                fputs("Error: --max-nodes requires a positive integer.\n", stderr)
                return nil
            }
            opts.maxNodes = n
            i += 2
        default:
            fputs("Error: unknown argument '\(args[i])'.\n", stderr)
            return nil
        }
    }
    if opts.pid == nil && opts.appQuery == nil {
        printUsage()
        return nil
    }
    return opts
}

// MARK: - AXUIElement Helpers

func axCopyValue(_ element: AXUIElement, _ attribute: String) -> CFTypeRef? {
    var value: CFTypeRef?
    let err = AXUIElementCopyAttributeValue(element, attribute as CFString, &value)
    return err == .success ? value : nil
}

func axString(_ element: AXUIElement, _ attribute: String) -> String? {
    guard let raw = axCopyValue(element, attribute) else { return nil }
    if let s = raw as? String {
        let trimmed = s.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? nil : trimmed
    }
    return nil
}

func axBool(_ element: AXUIElement, _ attribute: String) -> Bool? {
    guard let raw = axCopyValue(element, attribute) else { return nil }
    if let n = raw as? NSNumber { return n.boolValue }
    return nil
}

func axElement(_ element: AXUIElement, _ attribute: String) -> AXUIElement? {
    guard let raw = axCopyValue(element, attribute) else { return nil }
    guard CFGetTypeID(raw) == AXUIElementGetTypeID() else { return nil }
    return (raw as! AXUIElement)
}

func axChildren(_ element: AXUIElement) -> [AXUIElement] {
    guard let raw = axCopyValue(element, kAXChildrenAttribute) as? [Any] else { return [] }
    return raw.compactMap { item in
        let cf = item as CFTypeRef
        guard CFGetTypeID(cf) == AXUIElementGetTypeID() else { return nil }
        return (cf as! AXUIElement)
    }
}

func axFrame(_ element: AXUIElement) -> CGRect? {
    guard
        let posRaw = axCopyValue(element, kAXPositionAttribute),
        let sizeRaw = axCopyValue(element, kAXSizeAttribute),
        CFGetTypeID(posRaw) == AXValueGetTypeID(),
        CFGetTypeID(sizeRaw) == AXValueGetTypeID()
    else { return nil }

    var point = CGPoint.zero
    var size = CGSize.zero
    let posVal = posRaw as! AXValue
    let sizeVal = sizeRaw as! AXValue
    guard AXValueGetValue(posVal, .cgPoint, &point), AXValueGetValue(sizeVal, .cgSize, &size) else {
        return nil
    }
    return CGRect(origin: point, size: size)
}

/// Converts NSScreen bottom-left visible frames into Quartz/AX top-left coordinates.
func axVisibleScreenFrames() -> [CGRect] {
    guard let primaryHeight = NSScreen.screens.first?.frame.height else { return [] }
    return NSScreen.screens.map { screen in
        let vf = screen.visibleFrame
        let axY = primaryHeight - (vf.origin.y + vf.size.height)
        return CGRect(x: vf.origin.x, y: axY, width: vf.size.width, height: vf.size.height)
    }
}

// MARK: - Window ID Resolution & Screencapture (macOS 15+ Safe)

struct QuartzWindowInfo {
    let windowID: UInt32
    let bounds: CGRect
    let title: String
}

func fetchQuartzWindows(for pid: pid_t) -> [QuartzWindowInfo] {
    guard let rawList = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] else {
        return []
    }
    var out: [QuartzWindowInfo] = []
    for entry in rawList {
        guard
            let ownerPID = entry[kCGWindowOwnerPID as String] as? Int32,
            ownerPID == pid,
            let wid = entry[kCGWindowNumber as String] as? UInt32,
            let layer = entry[kCGWindowLayer as String] as? Int,
            layer == 0,
            let boundsDict = entry[kCGWindowBounds as String] as? NSDictionary,
            let rect = CGRect(dictionaryRepresentation: boundsDict)
        else { continue }
        let title = (entry[kCGWindowName as String] as? String) ?? ""
        out.append(QuartzWindowInfo(windowID: wid, bounds: rect, title: title))
    }
    return out
}

func matchWindowID(axRect: CGRect, title: String, candidates: [QuartzWindowInfo]) -> UInt32? {
    if let exact = candidates.first(where: {
        abs($0.bounds.origin.x - axRect.origin.x) <= 6 &&
        abs($0.bounds.origin.y - axRect.origin.y) <= 6 &&
        abs($0.bounds.size.width - axRect.size.width) <= 6 &&
        abs($0.bounds.size.height - axRect.size.height) <= 6
    }) {
        return exact.windowID
    }
    if !title.isEmpty, let byTitle = candidates.first(where: { $0.title == title }) {
        return byTitle.windowID
    }
    return candidates.first?.windowID
}

func captureWindowPNG(windowID: UInt32, destination: URL) -> Bool {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    process.arguments = ["-l", String(windowID), "-x", destination.path]
    let stderrPipe = Pipe()
    process.standardError = stderrPipe
    do {
        try process.run()
        process.waitUntilExit()
        return process.terminationStatus == 0 && FileManager.default.fileExists(atPath: destination.path)
    } catch {
        return false
    }
}

// MARK: - Live Menu Bar Audit

func inspectMenuBar(appElement: AXUIElement, findings: inout [Finding]) -> [String] {
    guard let menuBar = axElement(appElement, kAXMenuBarAttribute) else {
        findings.append(
            Finding(
                rule: "LIVE-03",
                severity: "WARN",
                target: "MenuBar",
                message: "Could not read AXMenuBar from target application (may be a background/agent app or missing AX focus).",
                remediation: "Verify standard Menu Bar items are exposed when the app is active."
            )
        )
        return []
    }

    let topItems = axChildren(menuBar)
    var topTitles: [String] = []
    var sawSettings = false
    var sawPreferences = false

    for item in topItems {
        let menuTitle = axString(item, kAXTitleAttribute) ?? ""
        if !menuTitle.isEmpty {
            topTitles.append(menuTitle)
        }
        var shortcutsSeen: [String: String] = [:]
        // Each AXMenuBarItem owns an AXMenu child containing AXMenuItems
        for submenu in axChildren(item) {
            for menuItem in axChildren(submenu) {
                let itemTitle = axString(menuItem, kAXTitleAttribute) ?? ""
                if itemTitle.isEmpty { continue }
                let lower = itemTitle.lowercased()
                if lower.hasPrefix("settings") {
                    sawSettings = true
                }
                if lower.hasPrefix("preferences") {
                    sawPreferences = true
                }
                if let cmdChar = axString(menuItem, kAXMenuItemCmdCharAttribute) {
                    let mods = (axCopyValue(menuItem, kAXMenuItemCmdModifiersAttribute) as? NSNumber)?.intValue ?? 0
                    let key = "\(mods):\(cmdChar.uppercased())"
                    if let prev = shortcutsSeen[key], prev != itemTitle {
                        findings.append(
                            Finding(
                                rule: "LIVE-03",
                                severity: "WARN",
                                target: "MenuBar/\(menuTitle)",
                                message: "Duplicate keyboard shortcut '\(cmdChar)' inside '\(menuTitle)' menu ('\(prev)' and '\(itemTitle)').",
                                remediation: "Assign distinct keyboard shortcuts to each item within the same menu."
                            )
                        )
                    } else {
                        shortcutsSeen[key] = itemTitle
                    }
                }
            }
        }
    }

    if sawPreferences && !sawSettings {
        findings.append(
            Finding(
                rule: "LIVE-03",
                severity: "WARN",
                target: "MenuBar/AppMenu",
                message: "App menu exposes legacy 'Preferences...' instead of 'Settings...'.",
                remediation: "Adopt macOS 13+ 'Settings...' terminology (automatic via the SwiftUI `Settings` scene)."
            )
        )
    }

    if topTitles.count < 3 {
        findings.append(
            Finding(
                rule: "LIVE-03",
                severity: "WARN",
                target: "MenuBar",
                message: "App exposes only \(topTitles.count) top-level menu(s): \(topTitles.joined(separator: ", ")).",
                remediation: "Ensure standard macOS menus (App, File, Edit, View, Window, Help) and all major app commands are present in the Menu Bar."
            )
        )
    }

    return topTitles
}

// MARK: - Live Window & AX Tree Audit

let interactiveRoles: Set<String> = [
    kAXButtonRole,
    kAXCheckBoxRole,
    kAXPopUpButtonRole,
    kAXTextFieldRole,
    kAXSliderRole,
    kAXRadioButtonRole,
    kAXMenuButtonRole,
    "AXSegmentedControl",
]

struct InspectedControl {
    let role: String
    let label: String
    let frame: CGRect
}

func elementHasReadableLabel(_ element: AXUIElement) -> String? {
    if let title = axString(element, kAXTitleAttribute) { return title }
    if let desc = axString(element, kAXDescriptionAttribute) { return desc }
    if let help = axString(element, kAXHelpAttribute) { return help }
    if let placeholder = axString(element, kAXPlaceholderValueAttribute) { return placeholder }
    // Check immediate static text children (common in SwiftUI custom button labels)
    for child in axChildren(element) {
        if axString(child, kAXRoleAttribute) == kAXStaticTextRole,
           let val = axString(child, kAXValueAttribute) ?? axString(child, kAXTitleAttribute) {
            return val
        }
    }
    return nil
}

func inspectWindow(
    _ window: AXUIElement,
    index: Int,
    screenFrames: [CGRect],
    quartzWindows: [QuartzWindowInfo],
    opts: CLIOptions,
    findings: inout [Finding]
) -> WindowSummary {
    let title = axString(window, kAXTitleAttribute) ?? "Window[\(index)]"
    let subrole = axString(window, kAXSubroleAttribute) ?? ""
    let rect = axFrame(window) ?? .zero

    // LIVE-01: Screen visible-frame fit
    if rect.width > 0 && rect.height > 0 && !screenFrames.isEmpty {
        let matchingScreen = screenFrames.max { a, b in
            let ia = a.intersection(rect)
            let ib = b.intersection(rect)
            let areaA = ia.isNull ? 0 : ia.width * ia.height
            let areaB = ib.isNull ? 0 : ib.width * ib.height
            return areaA < areaB
        }
        if let screen = matchingScreen {
            let tolerance: CGFloat = 4.0
            let expanded = screen.insetBy(dx: -tolerance, dy: -tolerance)
            if !expanded.contains(rect) {
                findings.append(
                    Finding(
                        rule: "LIVE-01",
                        severity: "WARN",
                        target: "Window(\(title))",
                        message: "Window frame (\(Int(rect.origin.x)), \(Int(rect.origin.y)), \(Int(rect.width))x\(Int(rect.height))) extends outside NSScreen visibleFrame.",
                        remediation: "Clamp default window size/placement to fit comfortably inside the active display's visibleFrame."
                    )
                )
            }
        }
    }

    // LIVE-02: Standard window controls on standard windows
    if subrole == kAXStandardWindowSubrole || subrole.isEmpty {
        let hasMinimize = axElement(window, kAXMinimizeButtonAttribute) != nil
        let hasZoom = axElement(window, kAXZoomButtonAttribute) != nil
        let hasFullScreen = axElement(window, kAXFullScreenButtonAttribute) != nil
        if !hasMinimize && !hasZoom && !hasFullScreen {
            findings.append(
                Finding(
                    rule: "LIVE-02",
                    severity: "WARN",
                    target: "Window(\(title))",
                    message: "Standard window exposes no minimize, zoom, or full-screen controls.",
                    remediation: "Preserve standard macOS window controls on primary workspace windows so users can resize, minimize, and enter Full-Screen mode."
                )
            )
        }
    }

    // Traverse AX hierarchy (BFS with node & depth cap)
    var queue: [(AXUIElement, Int, String)] = [(window, 0, title)]
    var visited = 0
    var hasToolbar = false
    var controlsByParent: [String: [InspectedControl]] = [:]
    var totalInteractive = 0

    while !queue.isEmpty && visited < opts.maxNodes {
        let (node, depth, parentKey) = queue.removeFirst()
        visited += 1

        let role = axString(node, kAXRoleAttribute) ?? ""
        if role == kAXToolbarRole {
            hasToolbar = true
        }

        let isEnabled = axBool(node, kAXEnabledAttribute) ?? true
        let isHidden = axBool(node, "AXHidden") ?? false

        if interactiveRoles.contains(role) && !isHidden {
            totalInteractive += 1
            let nodeSubrole = axString(node, kAXSubroleAttribute) ?? ""
            let isWindowChromeButton = [
                kAXCloseButtonSubrole,
                kAXMinimizeButtonSubrole,
                kAXZoomButtonSubrole,
                kAXFullScreenButtonSubrole,
            ].contains(nodeSubrole)

            let label = elementHasReadableLabel(node)
            let frame = axFrame(node) ?? .zero

            // LIVE-04: VoiceOver label check
            if label == nil && !isWindowChromeButton {
                findings.append(
                    Finding(
                        rule: "LIVE-04",
                        severity: "FAIL",
                        target: "Window(\(title))/\(role)",
                        message: "Interactive \(role) at (\(Int(frame.origin.x)), \(Int(frame.origin.y))) has no AXTitle, AXDescription, or AXHelp label.",
                        remediation: "Add `.accessibilityLabel(\"...\")` (and `.help(\"...\")` for toolbar/icon buttons) so VoiceOver and Voice Control can identify it."
                    )
                )
            }

            // LIVE-05: Undersized hit target check (skipping standard 12-14pt traffic-light chrome)
            if !isWindowChromeButton && frame.width > 0 && frame.height > 0 {
                if frame.width < 16 || frame.height < 16 {
                    findings.append(
                        Finding(
                            rule: "LIVE-05",
                            severity: "FAIL",
                            target: "Window(\(title))/\(role)(\(label ?? "unlabeled"))",
                            message: "Interactive \(role) target size \(Int(frame.width))x\(Int(frame.height)) pt is below the 16pt minimum clickable bound.",
                            remediation: "Increase control frame or padding so pointer and touch users can target it reliably."
                        )
                    )
                } else if role == kAXButtonRole && (frame.width < 20 || frame.height < 20) {
                    findings.append(
                        Finding(
                            rule: "LIVE-05",
                            severity: "WARN",
                            target: "Window(\(title))/\(role)(\(label ?? "unlabeled"))",
                            message: "Button '\(label ?? "unlabeled")' target size \(Int(frame.width))x\(Int(frame.height)) pt is smaller than the recommended 20x20 pt standard desktop button size.",
                            remediation: "Use standard macOS control sizing or add `.contentShape(Rectangle())` padding unless intentionally `.controlSize(.mini)`."
                        )
                    )
                }
            }

            // Record enabled, non-chrome visible peers for overlap detection
            if isEnabled && !isWindowChromeButton && frame.width > 0 && frame.height > 0 {
                controlsByParent[parentKey, default: []].append(
                    InspectedControl(role: role, label: label ?? role, frame: frame)
                )
            }
        }

        if depth < opts.maxDepth {
            let children = axChildren(node)
            let nextParentKey = "\(parentKey)/\(role)#\(visited)"
            for child in children {
                queue.append((child, depth + 1, nextParentKey))
            }
        }
    }

    // LIVE-06: Peer interactive control overlap check (> 25% of smaller control's area)
    for (_, peers) in controlsByParent where peers.count >= 2 {
        for i in 0..<peers.count {
            for j in (i + 1)..<peers.count {
                let a = peers[i]
                let b = peers[j]
                let inter = a.frame.intersection(b.frame)
                guard !inter.isNull && !inter.isEmpty else { continue }
                let interArea = inter.width * inter.height
                let minArea = min(a.frame.width * a.frame.height, b.frame.width * b.frame.height)
                if minArea > 0 && (interArea / minArea) > 0.25 {
                    findings.append(
                        Finding(
                            rule: "LIVE-06",
                            severity: "WARN",
                            target: "Window(\(title))",
                            message: "Peer controls '\(a.label)' and '\(b.label)' overlap by \(Int((interArea / minArea) * 100))%.",
                            remediation: "Verify layout spacing and minimum window width constraints so interactive controls never collide."
                        )
                    )
                }
            }
        }
    }

    // Optional screenshot capture via /usr/sbin/screencapture -l <windowID>
    let matchedWID = matchWindowID(axRect: rect, title: title, candidates: quartzWindows)
    var savedShot: String? = nil
    if let shotDir = opts.screenshotDir, let wid = matchedWID {
        let dirURL = URL(fileURLWithPath: shotDir)
        try? FileManager.default.createDirectory(at: dirURL, withIntermediateDirectories: true)
        let safeTitle = title
            .replacingOccurrences(of: "[^A-Za-z0-9_-]+", with: "-", options: .regularExpression)
            .trimmingCharacters(in: CharacterSet(charactersIn: "-"))
        let filename = "window-\(index)-\(safeTitle.isEmpty ? "untitled" : safeTitle).png"
        let outURL = dirURL.appendingPathComponent(filename)
        if captureWindowPNG(windowID: wid, destination: outURL) {
            savedShot = outURL.path
        } else {
            findings.append(
                Finding(
                    rule: "LIVE-01",
                    severity: "WARN",
                    target: "Window(\(title))",
                    message: "Failed to capture screenshot for windowID \(wid) via screencapture (check Screen Recording permission).",
                    remediation: "Grant Screen Recording permission to your terminal/runner in System Settings > Privacy & Security > Screen & System Audio Recording."
                )
            )
        }
    }

    return WindowSummary(
        title: title,
        frame: [Double(rect.origin.x), Double(rect.origin.y), Double(rect.width), Double(rect.height)],
        windowID: matchedWID,
        screenshotPath: savedShot,
        hasToolbar: hasToolbar,
        interactiveControls: totalInteractive
    )
}

// MARK: - Entry Point

func resolveRunningApp(opts: CLIOptions) -> NSRunningApplication? {
    if let pid = opts.pid {
        return NSRunningApplication(processIdentifier: pid)
    }
    if let query = opts.appQuery {
        let lower = query.lowercased()
        return NSWorkspace.shared.runningApplications.first { app in
            (app.bundleIdentifier?.lowercased() == lower) ||
            (app.localizedName?.lowercased() == lower) ||
            (app.executableURL?.lastPathComponent.lowercased() == lower)
        }
    }
    return nil
}

guard let opts = parseArgs() else {
    exit(2)
}

let axTrusted = AXIsProcessTrusted()
let screenRecGranted = CGPreflightScreenCaptureAccess()

if !axTrusted {
    let msg = "Accessibility permission required: grant access to your terminal or runner under System Settings > Privacy & Security > Accessibility."
    if opts.asJSON {
        let errPayload: [String: Any] = [
            "error": "accessibility_permission_denied",
            "status": "not_checked_tcc_missing",
            "tccPermissions": [
                "accessibility": false,
                "axTreeReadable": false,
                "axErrorCode": Int(AXError.apiDisabled.rawValue),
                "screenRecording": screenRecGranted,
                "status": "not_checked_tcc_missing",
                "note": msg,
            ],
            "message": msg,
        ]
        if let data = try? JSONSerialization.data(withJSONObject: errPayload, options: [.prettyPrinted]),
           let str = String(data: data, encoding: .utf8) {
            print(str)
        }
    } else {
        fputs("[NOT CHECKED - TCC] \(msg)\n", stderr)
    }
    exit(2)
}

guard let runningApp = resolveRunningApp(opts: opts) else {
    let desc = opts.pid.map { "PID \($0)" } ?? (opts.appQuery ?? "unknown")
    fputs("[ERROR] No running macOS application matched \(desc) (checked localizedName, executable name, and bundleIdentifier).\n", stderr)
    exit(2)
}

let pid = runningApp.processIdentifier
let appElement = AXUIElementCreateApplication(pid)
var findings: [Finding] = []

var probeWinVal: CFTypeRef?
let axProbeErr = AXUIElementCopyAttributeValue(appElement, kAXWindowsAttribute as CFString, &probeWinVal)
let axTreeReadable = (axProbeErr == .success)

let tccStatus: String
let tccNote: String?
if !axTreeReadable && (axProbeErr == .apiDisabled || axProbeErr == .cannotComplete) {
    tccStatus = "not_checked_tcc_missing"
    tccNote = "AXUIElement returned error \(axProbeErr.rawValue) despite AXIsProcessTrusted()=\(axTrusted); runner lacks live Accessibility TCC access (report live AX checks as Not Checked rather than 0 FAIL)."
} else if opts.screenshotDir != nil && !screenRecGranted {
    tccStatus = "not_checked_tcc_missing"
    tccNote = "Screen Recording TCC permission is not granted for this runner; window screenshots may fail."
} else {
    tccStatus = "ok"
    tccNote = nil
}

let tccPermissions = TCCPermissions(
    accessibility: axTrusted,
    axTreeReadable: axTreeReadable,
    axErrorCode: axProbeErr.rawValue,
    screenRecording: screenRecGranted,
    status: tccStatus,
    note: tccNote
)

let menuTitles = axTreeReadable ? inspectMenuBar(appElement: appElement, findings: &findings) : []
let screenFrames = axVisibleScreenFrames()
let quartzWindows = fetchQuartzWindows(for: pid)

var windowSummaries: [WindowSummary] = []
if axTreeReadable, let rawWindows = probeWinVal as? [Any] {
    let axWindows: [AXUIElement] = rawWindows.compactMap { item in
        let cf = item as CFTypeRef
        guard CFGetTypeID(cf) == AXUIElementGetTypeID() else { return nil }
        return (cf as! AXUIElement)
    }
    for (idx, win) in axWindows.enumerated() {
        let summary = inspectWindow(
            win,
            index: idx,
            screenFrames: screenFrames,
            quartzWindows: quartzWindows,
            opts: opts,
            findings: &findings
        )
        windowSummaries.append(summary)
    }
}

let failCount = findings.filter { $0.severity == "FAIL" }.count
let warnCount = findings.filter { $0.severity == "WARN" }.count

let report = InspectionReport(
    tool: "hig-inspect",
    version: "2.2.0",
    appName: runningApp.localizedName ?? "Unknown",
    executableName: runningApp.executableURL?.lastPathComponent,
    bundleIdentifier: runningApp.bundleIdentifier,
    pid: pid,
    tccPermissions: tccPermissions,
    menuBarItems: menuTitles,
    windows: windowSummaries,
    summary: ["fail": failCount, "warn": warnCount],
    findings: findings
)

if opts.asJSON {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    if let data = try? encoder.encode(report), let str = String(data: data, encoding: .utf8) {
        print(str)
    }
} else {
    print("macOS HIG Live Inspector (hig-inspect v2.2.0)")
    print("App: \(report.appName) (Exec: \(report.executableName ?? "unknown"), PID \(report.pid), Bundle: \(report.bundleIdentifier ?? "none"))")
    print("TCC Permissions: accessibility=\(tccPermissions.accessibility), axTreeReadable=\(tccPermissions.axTreeReadable) (err=\(tccPermissions.axErrorCode)), screenRecording=\(tccPermissions.screenRecording) [\(tccPermissions.status)]")
    if let note = tccPermissions.note {
        print("[NOT CHECKED] \(note)")
    }
    print("Menu Bar: \(report.menuBarItems.isEmpty ? "(unavailable)" : report.menuBarItems.joined(separator: " | "))")
    print("Windows inspected: \(report.windows.count)")
    for w in report.windows {
        let shotNote = w.screenshotPath.map { " | screenshot: \($0)" } ?? ""
        print("  - \(w.title): \(Int(w.frame[2]))x\(Int(w.frame[3])) (toolbar: \(w.hasToolbar), controls: \(w.interactiveControls)\(shotNote))")
    }
    print("Summary: \(failCount) FAIL, \(warnCount) WARN\n")
    if tccPermissions.status != "ok" {
        print("[NOT CHECKED] Live AX tree inspection skipped due to missing TCC permission (do not report as 0 FAIL).")
    } else if findings.isEmpty {
        print("[PASS] Zero live macOS HIG findings.")
    } else {
        for f in findings {
            print("[\(f.severity)] \(f.rule) \(f.target)")
            print("  \(f.message)")
            print("  Fix: \(f.remediation)")
        }
    }
}

if tccPermissions.status != "ok" && !axTreeReadable {
    exit(2)
}

if opts.failOn == "fail" && failCount > 0 {
    exit(1)
}
if opts.failOn == "warn" && (failCount > 0 || warnCount > 0) {
    exit(1)
}
exit(0)
