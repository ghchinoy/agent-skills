// PerfOracleUITests.swift — Drop-in macOS XCTMetric Runtime Performance Oracle
//
// Add this file to your macOS UI Test target to measure:
//   1. Cold launch "quick bounce" latency to first responsive frame
//      (XCTApplicationLaunchMetric(waitUntilResponsive: true)).
//   2. Steady-state CPU, Memory, and Wall-Clock budgets during UI interaction.
//   3. Custom OSSignposter intervals (FirstFrame / HydrateWorkspace) matching
//      references/LaunchSignpost.swift.
//
// Run headlessly via:
//   xcodebuild test -scheme <YourMacScheme> -destination 'platform=macOS' -only-testing:<YourUITestTarget>/PerfOracleUITests

import XCTest

final class PerfOracleUITests: XCTestCase {
    private let subsystem = "com.example.MacApp" // Match LaunchTelemetry.subsystem

    /// Authoritative quick-bounce oracle: measures time from process start until
    /// the app renders its first frame and becomes responsive to user events.
    func testColdLaunchQuickBounceMetric() throws {
        let app = XCUIApplication()
        let options = XCTMeasureOptions()
        options.iterationCount = 5

        measure(
            metrics: [XCTApplicationLaunchMetric(waitUntilResponsive: true)],
            options: options
        ) {
            app.launch()
        }
    }

    /// Measures steady-state CPU, Memory, and Clock cost while exercising core UI.
    func testSteadyStateInteractionBudget() throws {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.windows.firstMatch.waitForExistence(timeout: 5))

        let options = XCTMeasureOptions()
        options.iterationCount = 5

        measure(
            metrics: [
                XCTClockMetric(),
                XCTCPUMetric(application: app),
                XCTMemoryMetric(application: app),
            ],
            options: options
        ) {
            // Exercise a typical scroll or navigation interaction in your app.
            let window = app.windows.firstMatch
            window.scroll(byDeltaX: 0, deltaY: -300)
            window.scroll(byDeltaX: 0, deltaY: 300)
        }

        app.terminate()
    }

    /// Measures custom OSSignposter launch intervals emitted via LaunchSignpost.swift.
    func testLaunchSignpostIntervals() throws {
        let app = XCUIApplication()
        let firstFrameMetric = XCTOSSignpostMetric(
            subsystem: subsystem,
            category: "launch",
            name: "FirstFrame"
        )
        let hydrateMetric = XCTOSSignpostMetric(
            subsystem: subsystem,
            category: "launch",
            name: "HydrateWorkspace"
        )

        let options = XCTMeasureOptions()
        options.iterationCount = 3

        measure(metrics: [firstFrameMetric, hydrateMetric], options: options) {
            app.launch()
            _ = app.windows.firstMatch.waitForExistence(timeout: 5)
            app.terminate()
        }
    }
}
