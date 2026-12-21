// HIGOracleUITests.swift — Drop-in macOS 14+ XCTest Runtime HIG Oracle
//
// Add this file to your macOS UI Test target to verify rendered contrast,
// hit regions, element descriptions, parent-child accessibility integrity,
// standard Menu Bar items, Settings (⌘,), and Full Keyboard Access.
//
// Run via:
//   xcodebuild test -scheme <YourMacScheme> -destination 'platform=macOS' -only-testing:<YourUITestTarget>/HIGOracleUITests

import XCTest

@available(macOS 14.0, *)
final class HIGOracleUITests: XCTestCase {
    private var app: XCUIApplication!

    override func setUpWithError() throws {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launch()
    }

    override func tearDownWithError() throws {
        app.terminate()
    }

    /// Runs Apple's built-in Accessibility Inspector checks (contrast, hit regions,
    /// element descriptions, parent/child hierarchy, and clipped text) on the active UI.
    func testAppleAccessibilityAudit() throws {
        XCTAssertTrue(app.windows.firstMatch.waitForExistence(timeout: 5), "App must display a primary window on launch.")

        try app.performAccessibilityAudit(for: .all) { issue in
            // Return `true` only for explicitly reviewed exceptions.
            _ = issue
            return false
        }
    }

    /// Verifies that core standard macOS Menu Bar menus exist and legacy "Preferences" is avoided.
    func testStandardMenuBarStructure() throws {
        let menuBar = app.menuBars.firstMatch
        XCTAssertTrue(menuBar.exists, "macOS app must present a Menu Bar.")

        for expectedMenu in ["File", "Edit", "Window", "Help"] {
            XCTAssertTrue(
                menuBar.menuBarItems[expectedMenu].exists,
                "Expected standard '\(expectedMenu)' top-level menu in the Menu Bar."
            )
        }

        // Open the app menu (index 1, immediately after the Apple menu at index 0)
        // and confirm legacy "Preferences..." terminology is not used.
        let appMenuItem = menuBar.menuBarItems.element(boundBy: 1)
        appMenuItem.click()
        XCTAssertFalse(
            appMenuItem.menuItems["Preferences…"].exists || appMenuItem.menuItems["Preferences..."].exists,
            "Use 'Settings…' instead of legacy 'Preferences…' (macOS 13+ HIG)."
        )
        // Dismiss menu with Escape
        app.typeKey(.escape, modifierFlags: [])
    }

    /// Verifies standard macOS Settings shortcut (⌘,) opens a Settings window if the app exposes Settings.
    func testSettingsShortcutIfPresent() throws {
        let menuBar = app.menuBars.firstMatch
        let appMenuItem = menuBar.menuBarItems.element(boundBy: 1)
        appMenuItem.click()
        let hasSettings =
            appMenuItem.menuItems["Settings…"].exists ||
            appMenuItem.menuItems["Settings..."].exists
        app.typeKey(.escape, modifierFlags: [])

        try XCTSkipUnless(hasSettings, "App menu does not declare a Settings item; skipping ⌘, oracle.")

        let beforeCount = app.windows.count
        app.typeKey(",", modifierFlags: .command)

        let settingsAppeared = app.windows.count > beforeCount || app.windows["Settings"].waitForExistence(timeout: 2)
        XCTAssertTrue(settingsAppeared, "Pressing ⌘, must open the standard macOS Settings window.")

        // Run Accessibility audit on the Settings window too
        try app.performAccessibilityAudit(for: [.contrast, .elementDescription, .hitRegion, .parentChild])

        // Close Settings via standard ⌘W shortcut
        app.typeKey("w", modifierFlags: .command)
    }

    /// Smoke-tests Full Keyboard Access Tab traversal so keyboard-only users don't hit dead focus traps.
    func testKeyboardTabTraversalDoesNotCrashOrFreeze() throws {
        XCTAssertTrue(app.windows.firstMatch.waitForExistence(timeout: 5))
        for _ in 0..<8 {
            app.typeKey(.tab, modifierFlags: [])
        }
        XCTAssertTrue(app.windows.firstMatch.exists, "Window remained responsive across keyboard Tab traversal.")
    }
}
