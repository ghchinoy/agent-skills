// Reference: macOS PlatformMenuBar Command Parity WITHOUT Root Rebuild Storms.
//
// Key patterns demonstrated:
// 1. Scoped `ValueNotifier<_MenuBarSnapshot>` + cached `child` (`MacosApp.router`)
//    so the app shell NEVER rebuilds on unrelated AppState notifications.
// 2. Full `App`, `File`, `Edit`, and `View` menus matching Apple macOS HIG.
// 3. Working `Edit` menu text intents dispatched to `FocusManager.instance.primaryFocus`
//    (never dead `onSelected: null` Edit items).
// 4. `shellNavigatorKey` lookup so Menu Bar `Toggle Sidebar` / `Toggle Inspector`
//    can safely reach `MacosWindowScope` inside the router shell.

import 'package:flutter/cupertino.dart';
import 'package:flutter/services.dart';
import 'package:macos_ui/macos_ui.dart';

/// Immutable snapshot containing ONLY the fields that affect Menu Bar labels/enabled states.
@immutable
class MenuBarSnapshot {
  final bool hasActiveWorkspace;
  final bool showClosedItems;
  final int activeViewIndex;

  const MenuBarSnapshot({
    required this.hasActiveWorkspace,
    required this.showClosedItems,
    required this.activeViewIndex,
  });

  @override
  bool operator ==(Object other) =>
      other is MenuBarSnapshot &&
      other.hasActiveWorkspace == hasActiveWorkspace &&
      other.showClosedItems == showClosedItems &&
      other.activeViewIndex == activeViewIndex;

  @override
  int get hashCode => Object.hash(hasActiveWorkspace, showClosedItems, activeViewIndex);
}

/// Dispatches standard Flutter editing [Intent]s to the currently focused widget.
void invokeFocusedIntent(Intent intent) {
  final ctx = FocusManager.instance.primaryFocus?.context;
  if (ctx != null) {
    Actions.maybeInvoke(ctx, intent);
  }
}

/// Example root wrapper showing cached `child` so `MacosApp.router` stays constant.
class DesktopMenuBarShell extends StatelessWidget {
  final ValueNotifier<MenuBarSnapshot> menuSnapshot;
  final GlobalKey<NavigatorState> shellNavigatorKey;
  final VoidCallback onOpenSettings;
  final VoidCallback onAddWorkspace;
  final VoidCallback onNewItem;
  final VoidCallback onRefresh;
  final VoidCallback onOpenCommandPalette;
  final VoidCallback onToggleShowClosed;
  final ValueChanged<int> onSelectView;
  final Widget appChild; // Pass pre-built MacosApp.router here!

  const DesktopMenuBarShell({
    super.key,
    required this.menuSnapshot,
    required this.shellNavigatorKey,
    required this.onOpenSettings,
    required this.onAddWorkspace,
    required this.onNewItem,
    required this.onRefresh,
    required this.onOpenCommandPalette,
    required this.onToggleShowClosed,
    required this.onSelectView,
    required this.appChild,
  });

  MacosWindowScope? _windowScope() {
    final ctx = shellNavigatorKey.currentContext;
    if (ctx == null) return null;
    return MacosWindowScope.maybeOf(ctx);
  }

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<MenuBarSnapshot>(
      valueListenable: menuSnapshot,
      child: appChild, // Crucial: prevents MacosApp.router rebuilds!
      builder: (context, snap, child) {
        return PlatformMenuBar(
          menus: [
            // 1. App Menu
            PlatformMenu(
              label: 'MyApp',
              menus: [
                if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.about))
                  const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.about),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Settings…',
                      shortcut: const SingleActivator(LogicalKeyboardKey.comma, meta: true),
                      onSelected: onOpenSettings,
                    ),
                  ],
                ),
                PlatformMenuItemGroup(
                  members: [
                    if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.hide))
                      const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.hide),
                    if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.hideOtherApplications))
                      const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.hideOtherApplications),
                    if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.showAllApplications))
                      const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.showAllApplications),
                  ],
                ),
                if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.quit))
                  const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.quit),
              ],
            ),

            // 2. File Menu
            PlatformMenu(
              label: 'File',
              menus: [
                PlatformMenuItem(
                  label: 'Add Workspace…',
                  shortcut: const SingleActivator(LogicalKeyboardKey.keyO, meta: true),
                  onSelected: onAddWorkspace,
                ),
                PlatformMenuItem(
                  label: 'New Item…',
                  shortcut: const SingleActivator(LogicalKeyboardKey.keyN, meta: true),
                  onSelected: snap.hasActiveWorkspace ? onNewItem : null,
                ),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Refresh Workspace',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyR, meta: true),
                      onSelected: snap.hasActiveWorkspace ? onRefresh : null,
                    ),
                  ],
                ),
              ],
            ),

            // 3. Edit Menu (active text editing intents — NEVER onSelected: null!)
            PlatformMenu(
              label: 'Edit',
              menus: [
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Undo',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyZ, meta: true),
                      onSelected: () => invokeFocusedIntent(
                        const UndoTextIntent(SelectionChangedCause.keyboard),
                      ),
                    ),
                    PlatformMenuItem(
                      label: 'Redo',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyZ, meta: true, shift: true),
                      onSelected: () => invokeFocusedIntent(
                        const RedoTextIntent(SelectionChangedCause.keyboard),
                      ),
                    ),
                  ],
                ),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Cut',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyX, meta: true),
                      onSelected: () => invokeFocusedIntent(
                        CopySelectionTextIntent.cut(SelectionChangedCause.keyboard),
                      ),
                    ),
                    PlatformMenuItem(
                      label: 'Copy',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyC, meta: true),
                      onSelected: () => invokeFocusedIntent(CopySelectionTextIntent.copy),
                    ),
                    PlatformMenuItem(
                      label: 'Paste',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyV, meta: true),
                      onSelected: () => invokeFocusedIntent(
                        const PasteTextIntent(SelectionChangedCause.keyboard),
                      ),
                    ),
                    PlatformMenuItem(
                      label: 'Select All',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyA, meta: true),
                      onSelected: () => invokeFocusedIntent(
                        const SelectAllTextIntent(SelectionChangedCause.keyboard),
                      ),
                    ),
                  ],
                ),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Find / Command Palette…',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyK, meta: true),
                      onSelected: onOpenCommandPalette,
                    ),
                  ],
                ),
              ],
            ),

            // 4. View Menu
            PlatformMenu(
              label: 'View',
              menus: [
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Dashboard',
                      shortcut: const SingleActivator(LogicalKeyboardKey.digit1, meta: true),
                      onSelected: () => onSelectView(0),
                    ),
                    PlatformMenuItem(
                      label: 'Board',
                      shortcut: const SingleActivator(LogicalKeyboardKey.digit2, meta: true),
                      onSelected: () => onSelectView(1),
                    ),
                  ],
                ),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: snap.showClosedItems ? 'Hide Closed Items' : 'Show Closed Items',
                      onSelected: onToggleShowClosed,
                    ),
                  ],
                ),
                PlatformMenuItemGroup(
                  members: [
                    PlatformMenuItem(
                      label: 'Toggle Sidebar',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyS, meta: true, control: true),
                      onSelected: () => _windowScope()?.toggleSidebar(),
                    ),
                    PlatformMenuItem(
                      label: 'Toggle Inspector',
                      shortcut: const SingleActivator(LogicalKeyboardKey.keyI, meta: true, alt: true),
                      onSelected: () => _windowScope()?.toggleEndSidebar(),
                    ),
                  ],
                ),
                if (PlatformProvidedMenuItem.hasMenu(PlatformProvidedMenuItemType.toggleFullScreen))
                  const PlatformProvidedMenuItem(type: PlatformProvidedMenuItemType.toggleFullScreen),
              ],
            ),
          ],
          child: child!,
        );
      },
    );
  }
}
