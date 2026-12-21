import SwiftUI

// MARK: - Idiomatic macOS Scene & Window Management
//
// Demonstrates standard macOS scenes:
//   - Resizable main WindowGroup with NavigationSplitView, trailing Inspector,
//     and a customizable unified toolbar.
//   - Single-instance auxiliary Window.
//   - Dedicated Settings scene (automatically wired to App > Settings... / Cmd+,).
//   - Optional MenuBarExtra for lightweight status utilities.

@main
struct WorkspaceMacApp: App {
    @AppStorage("showLineNumbers") private var showLineNumbers = true
    @AppStorage("autoSaveInterval") private var autoSaveInterval = 30

    var body: some Scene {
        // 1. Primary Application Window
        WindowGroup("Workspace", id: "main") {
            WorkspaceRootView()
                .frame(minWidth: 720, minHeight: 460)
        }
        .defaultSize(width: 1080, height: 700)
        .windowResizability(.contentMinSize)
        .commands {
            SidebarCommands()
            ToolbarCommands()
            InspectorCommands()
        }

        // 2. Single-Instance Auxiliary Window (e.g. Activity Monitor / Console)
        Window("Activity", id: "activity") {
            ActivityWindowView()
                .frame(minWidth: 360, minHeight: 240)
        }
        .defaultSize(width: 440, height: 320)
        .keyboardShortcut("0", modifiers: [.command, .option])

        // 3. Standard macOS Settings Window (Cmd+,)
        Settings {
            AppSettingsView(
                showLineNumbers: $showLineNumbers,
                autoSaveInterval: $autoSaveInterval
            )
        }
    }
}

struct WorkspaceRootView: View {
    @State private var selectedSection: String? = "Inbox"
    @State private var showInspector = true
    @State private var searchText = ""

    private let sections = ["Inbox", "Projects", "Templates", "Archive"]

    var body: some View {
        NavigationSplitView {
            // Leading Sidebar: high-level app navigation.
            List(sections, id: \.self, selection: $selectedSection) { section in
                Label(section, systemImage: "folder")
            }
            .navigationSplitViewColumnWidth(min: 180, ideal: 220, max: 320)
        } detail: {
            WorkspaceDetailView(section: selectedSection ?? "Inbox", query: searchText)
                .searchable(text: $searchText, prompt: "Filter items")
                .inspector(isPresented: $showInspector) {
                    // Trailing Inspector: metadata & properties for the current selection.
                    WorkspaceInspectorView(section: selectedSection ?? "Inbox")
                        .inspectorColumnWidth(min: 240, ideal: 280, max: 360)
                }
        }
        .toolbar(id: "workspace-main") {
            ToolbarItem(id: "new-item", placement: .primaryAction) {
                Button {
                    // Create new item — mirror this command in the Menu Bar.
                } label: {
                    Label("New Item", systemImage: "plus")
                }
                .help("New Item (⌘N)")
            }

            ToolbarItem(id: "toggle-inspector", placement: .automatic) {
                Button {
                    showInspector.toggle()
                } label: {
                    Label("Toggle Inspector", systemImage: "sidebar.trailing")
                }
                .help("Show or Hide Inspector")
            }
        }
    }
}

struct WorkspaceDetailView: View {
    let section: String
    let query: String

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(section)
                .font(.title)
            if !query.isEmpty {
                Text("Filtering by: \(query)")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
            Spacer()
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .padding(20)
    }
}

struct WorkspaceInspectorView: View {
    let section: String

    var body: some View {
        Form {
            Section("Selection") {
                LabeledContent("Section", value: section)
                LabeledContent("Status", value: "Active")
            }
        }
        .formStyle(.grouped)
        .padding(.vertical, 8)
    }
}

struct ActivityWindowView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Background Tasks")
                .font(.headline)
            Text("No active tasks.")
                .foregroundStyle(.secondary)
            Spacer()
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .padding(16)
    }
}

struct AppSettingsView: View {
    @Binding var showLineNumbers: Bool
    @Binding var autoSaveInterval: Int

    var body: some View {
        // TabView inside Settings automatically adopts macOS preference window chrome
        // and sizes cleanly per tab without forcing rigid .fixedSize() clipping.
        TabView {
            Form {
                Toggle("Show line numbers", isOn: $showLineNumbers)
                Stepper("Auto-save every \(autoSaveInterval)s", value: $autoSaveInterval, in: 10...300, step: 10)
            }
            .formStyle(.grouped)
            .tabItem {
                Label("General", systemImage: "gearshape")
            }

            Form {
                Text("Configure appearance and accessibility options in System Settings.")
                    .font(.callout)
                    .foregroundStyle(.secondary)
            }
            .formStyle(.grouped)
            .tabItem {
                Label("Advanced", systemImage: "slider.horizontal.3")
            }
        }
        .frame(minWidth: 420, minHeight: 220)
        .padding(16)
    }
}
