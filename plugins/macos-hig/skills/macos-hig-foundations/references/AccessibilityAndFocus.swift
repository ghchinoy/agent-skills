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
