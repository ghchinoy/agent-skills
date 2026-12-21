import Foundation
import OSLog
import SwiftUI

// MARK: - Quick-Bounce Launch Instrumentation & Off-Main Bootstrap
//
// Pattern:
//   1. Render the first SwiftUI frame immediately with cheap placeholder state.
//   2. Bracket launch -> first-frame and async hydration using OSSignposter so
//      both Instruments (App Launch / Time Profiler) and XCTOSSignpostMetric
//      measure exact wall-clock cost.
//   3. Perform disk I/O and decoding off @MainActor (using `@concurrent` on
//      Swift 6.2+ or `Task.detached` for earlier language modes) and assign
//      only the finished model back on @MainActor.

enum LaunchTelemetry {
    static let subsystem = Bundle.main.bundleIdentifier ?? "com.example.MacApp"
    static let logger = Logger(subsystem: subsystem, category: "launch")
    static let signposter = OSSignposter(subsystem: subsystem, category: "launch")
}

struct WorkspaceSummary: Sendable, Identifiable {
    let id: String
    let title: String
    let itemCount: Int
}

struct WorkspaceStore: Sendable {
    /// Runs intentionally off @MainActor to avoid blocking the first rendered frame.
    /// On Swift 6.2+ with NonisolatedNonsendingByDefault enabled, mark heavy
    /// nonisolated async functions `@concurrent` (or run inside `Task.detached`)
    /// so they do not inherit @MainActor from the caller.
    func loadWorkspaceIndex(from directory: URL) async throws -> [WorkspaceSummary] {
        try await Task.detached(priority: .userInitiated) {
            let interval = LaunchTelemetry.signposter.beginInterval("HydrateWorkspace")
            defer { LaunchTelemetry.signposter.endInterval("HydrateWorkspace", interval) }

            let urls = try FileManager.default.contentsOfDirectory(
                at: directory,
                includingPropertiesForKeys: [.isRegularFileKey],
                options: [.skipsHiddenFiles]
            )

            return urls.prefix(200).map { url in
                WorkspaceSummary(
                    id: url.path,
                    title: url.lastPathComponent,
                    itemCount: 1
                )
            }
        }.value
    }
}

@MainActor
@Observable
final class QuickBounceViewModel {
    private(set) var items: [WorkspaceSummary] = []
    private(set) var isLoading = false

    private let store = WorkspaceStore()
    private var launchInterval: OSSignpostIntervalState?

    // Cheap init: zero disk reads, zero JSON decoding, zero subprocess calls.
    init() {
        launchInterval = LaunchTelemetry.signposter.beginInterval("FirstFrame")
    }

    func markFirstFrameRendered() {
        guard let interval = launchInterval else { return }
        LaunchTelemetry.signposter.endInterval("FirstFrame", interval)
        launchInterval = nil
    }

    func hydrate(directory: URL) async {
        guard !isLoading else { return }
        isLoading = true
        defer { isLoading = false }

        do {
            let loaded = try await store.loadWorkspaceIndex(from: directory)
            items = loaded
        } catch {
            LaunchTelemetry.logger.error("Workspace hydration failed: \(error.localizedDescription, privacy: .public)")
        }
    }
}

struct QuickBounceRootView: View {
    @State private var model = QuickBounceViewModel()
    let workspaceURL: URL

    var body: some View {
        Group {
            if model.isLoading && model.items.isEmpty {
                ProgressView("Loading workspace…")
            } else {
                // Use List or LazyVStack (never eager VStack over large ForEach inside ScrollView).
                List(model.items) { item in
                    Text(item.title)
                }
            }
        }
        .onAppear {
            model.markFirstFrameRendered()
        }
        .task {
            await model.hydrate(directory: workspaceURL)
        }
    }
}
