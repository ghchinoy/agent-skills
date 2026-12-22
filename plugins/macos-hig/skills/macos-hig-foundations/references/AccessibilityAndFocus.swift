import SwiftUI

// MARK: - Accessibility, Full Keyboard Access & System Adaptations
//
// Demonstrates VoiceOver labels, Full Keyboard Access (@FocusState + focusSection),
// Reduce Motion, Increase Contrast, Differentiate Without Color, and semantic styles.

enum BuildHealth: String, CaseIterable, Identifiable {
    case passing = "Passing"
    case warning = "Warning"
    case failing = "Failing"

    var id: String { rawValue }

    var symbolName: String {
        switch self {
        case .passing: return "checkmark.circle.fill"
        case .warning: return "exclamationmark.triangle.fill"
        case .failing: return "xmark.octagon.fill"
        }
    }

    var semanticColor: Color {
        switch self {
        case .passing: return .green
        case .warning: return .orange
        case .failing: return .red
        }
    }
}

struct AccessibleStatusPanel: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.accessibilityDifferentiateWithoutColor) private var differentiateWithoutColor
    @Environment(\.colorSchemeContrast) private var contrast

    @FocusState private var focusedControl: ControlFocus?
    @State private var selectedHealth: BuildHealth = .passing
    @State private var showDetails = false

    enum ControlFocus: Hashable {
        case statusPicker
        case refreshButton
        case detailsToggle
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 12) {
                // Status indicator pairs color with an SF Symbol and text label so
                // meaning is preserved when Differentiate Without Color is enabled.
                Label {
                    Text(selectedHealth.rawValue)
                        .font(.headline)
                } icon: {
                    Image(systemName: selectedHealth.symbolName)
                        .foregroundStyle(selectedHealth.semanticColor)
                        .accessibilityHidden(true)
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 6)
                .background(
                    Color(nsColor: .controlBackgroundColor),
                    in: RoundedRectangle(cornerRadius: 8, style: .continuous)
                )
                .overlay(
                    RoundedRectangle(cornerRadius: 8, style: .continuous)
                        .stroke(
                            contrast == .increased ? Color.primary : Color(nsColor: .separatorColor),
                            lineWidth: contrast == .increased ? 1.5 : 0.5
                        )
                )
                .accessibilityElement(children: .combine)
                .accessibilityLabel("Build status: \(selectedHealth.rawValue)")

                if differentiateWithoutColor {
                    Text("[\(selectedHealth.rawValue.uppercased())]")
                        .font(.caption.monospaced())
                        .foregroundStyle(.secondary)
                }

                Spacer()

                // Icon-only buttons MUST declare both .accessibilityLabel and .help (tooltip).
                Button {
                    refreshStatus()
                } label: {
                    Image(systemName: "arrow.clockwise")
                }
                .accessibilityLabel("Refresh Status")
                .help("Refresh Status (⌘R)")
                .keyboardShortcut("r", modifiers: .command)
                .focused($focusedControl, equals: .refreshButton)
            }
            .focusSection()

            Picker("Simulate Status", selection: $selectedHealth) {
                ForEach(BuildHealth.allCases) { state in
                    Text(state.rawValue).tag(state)
                }
            }
            .pickerStyle(.segmented)
            .focused($focusedControl, equals: .statusPicker)

            Toggle("Show Diagnostics", isOn: Binding(
                get: { showDetails },
                set: { newValue in
                    // Honor Reduce Motion by disabling spring transitions when requested.
                    if reduceMotion {
                        showDetails = newValue
                    } else {
                        withAnimation(.easeInOut(duration: 0.15)) {
                            showDetails = newValue
                        }
                    }
                }
            ))
            .focused($focusedControl, equals: .detailsToggle)

            if showDetails {
                Text("Elapsed time: 0.14s — uses monospaced digits to prevent horizontal jitter.")
                    .font(.footnote.monospacedDigit())
                    .foregroundStyle(.secondary)
                    .transition(reduceMotion ? .identity : .opacity)
            }
        }
        .padding(20)
        .frame(minWidth: 360)
        .onAppear {
            focusedControl = .statusPicker
        }
    }

    private func refreshStatus() {
        // Trigger async refresh
    }
}

// MARK: - Desktop Reading-Scale Presets (TYP-01 Remediation Pattern)
//
// Avoid NSFont.systemFont(ofSize: base + delta) when implementing Cmd+/Cmd-/Cmd+0
// desktop reading zoom. Instead, keep every Text view on semantic styles (.headline,
// .body, .callout, .caption) and scale the entire workspace cleanly via .dynamicTypeSize(_:).

enum DesktopReadingScale: String, CaseIterable, Identifiable {
    case compact = "compact"
    case standard = "standard"
    case comfortable = "comfortable"
    case large = "large"

    var id: String { rawValue }

    var label: String {
        switch self {
        case .compact: return "Compact"
        case .standard: return "Standard"
        case .comfortable: return "Comfortable"
        case .large: return "Large"
        }
    }

    var dynamicTypeSize: DynamicTypeSize {
        switch self {
        case .compact: return .medium
        case .standard: return .large
        case .comfortable: return .xLarge
        case .large: return .xxLarge
        }
    }

    var nextLarger: DesktopReadingScale {
        let all = Self.allCases
        guard let idx = all.firstIndex(of: self), idx + 1 < all.count else { return self }
        return all[idx + 1]
    }

    var nextSmaller: DesktopReadingScale {
        let all = Self.allCases
        guard let idx = all.firstIndex(of: self), idx > 0 else { return self }
        return all[idx - 1]
    }
}

struct ReadingScaleWorkspace<Content: View>: View {
    @AppStorage("desktopReadingScale") private var scaleRaw: String = DesktopReadingScale.standard.rawValue
    @ViewBuilder let content: () -> Content

    private var scale: DesktopReadingScale {
        DesktopReadingScale(rawValue: scaleRaw) ?? .standard
    }

    var body: some View {
        content()
            .dynamicTypeSize(scale.dynamicTypeSize)
    }
}

struct ReadingScaleCommands: Commands {
    @AppStorage("desktopReadingScale") private var scaleRaw: String = DesktopReadingScale.standard.rawValue

    private var scale: DesktopReadingScale {
        DesktopReadingScale(rawValue: scaleRaw) ?? .standard
    }

    var body: some Commands {
        CommandGroup(after: .textFormatting) {
            Button("Increase Reading Size") {
                scaleRaw = scale.nextLarger.rawValue
            }
            .keyboardShortcut("+", modifiers: .command)
            .disabled(scale == .large)

            Button("Decrease Reading Size") {
                scaleRaw = scale.nextSmaller.rawValue
            }
            .keyboardShortcut("-", modifiers: .command)
            .disabled(scale == .compact)

            Button("Reset Reading Size") {
                scaleRaw = DesktopReadingScale.standard.rawValue
            }
            .keyboardShortcut("0", modifiers: .command)
            .disabled(scale == .standard)
        }
    }
}
