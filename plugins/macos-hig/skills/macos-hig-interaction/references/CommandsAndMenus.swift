import SwiftUI

// MARK: - Idiomatic macOS Menu Bar Commands & Active-Window Routing
//
// HIG Rules:
//   - Every toolbar and primary app command must also appear in the Menu Bar.
//   - Route commands to the active window via @FocusedValue / @FocusedBinding.
//   - Include built-in command sets (SidebarCommands, ToolbarCommands, InspectorCommands,
//     FindCommands) rather than rebuilding standard menus from scratch.

struct DocumentActions {
    let createItem: () -> Void
    let exportSelection: () -> Void
    let toggleFavorite: () -> Void
    let canExport: Bool
}

private struct DocumentActionsKey: FocusedValueKey {
    typealias Value = DocumentActions
}

extension FocusedValues {
    var documentActions: DocumentActions? {
        get { self[DocumentActionsKey.self] }
        set { self[DocumentActionsKey.self] = newValue }
    }
}

struct WorkspaceCommands: Commands {
    @FocusedValue(\.documentActions) private var actions

    var body: some Commands {
        // Add to the standard File menu without deleting system New Window behavior.
        CommandGroup(after: .newItem) {
            Button("New Item") {
                actions?.createItem()
            }
            .keyboardShortcut("n", modifiers: [.command, .shift])
            .disabled(actions == nil)

            Divider()

            Button("Export Selection...") {
                actions?.exportSelection()
            }
            .keyboardShortcut("e", modifiers: [.command, .shift])
            .disabled(!(actions?.canExport ?? false))
        }

        // App-specific top-level menu using standard macOS naming and ellipsis conventions.
        CommandMenu("Item") {
            Button("Toggle Favorite") {
                actions?.toggleFavorite()
            }
            .keyboardShortcut("d", modifiers: .command)
            .disabled(actions == nil)
        }
    }
}

@main
struct MenusExampleApp: App {
    var body: some Scene {
        WindowGroup {
            MenuAwareContentView()
        }
        .commands {
            SidebarCommands()
            ToolbarCommands()
            InspectorCommands()
            WorkspaceCommands()
        }

        // Automatically populates [App Name] > Settings... (Cmd+,)
        Settings {
            Form {
                Text("Application settings live in the standard Settings scene.")
            }
            .formStyle(.grouped)
            .frame(minWidth: 380, minHeight: 160)
            .padding()
        }
    }
}

struct MenuAwareContentView: View {
    @Environment(\.undoManager) private var undoManager
    @State private var items = ["Design Spec", "Release Notes"]
    @State private var selection: String? = "Design Spec"
    @State private var isExporting = false

    var body: some View {
        List(items, id: \.self, selection: $selection) { item in
            Text(item)
                // Contextual right-click menu mirrors Menu Bar actions (never exclusive).
                .contextMenu {
                    Button("Toggle Favorite") { toggleFavorite() }
                    Button("Export...") { isExporting = true }
                }
        }
        .focusedSceneValue(
            \.documentActions,
            DocumentActions(
                createItem: createItem,
                exportSelection: { isExporting = true },
                toggleFavorite: toggleFavorite,
                canExport: selection != nil
            )
        )
        .navigationTitle("Documents")
    }

    private func createItem() {
        let newTitle = "Untitled \(items.count + 1)"
        items.append(newTitle)
        undoManager?.registerUndo(withTarget: NSObject()) { _ in
            // Wire UndoManager to your model object in production code.
        }
    }

    private func toggleFavorite() {}
}
