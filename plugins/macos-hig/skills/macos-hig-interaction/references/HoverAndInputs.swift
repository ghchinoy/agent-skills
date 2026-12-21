import SwiftUI

// MARK: - Accessible Pointer, Keyboard & Touch Input Patterns (macOS)
//
// HIG Rules:
//   - Never rely solely on hover to expose actions or interactivity.
//   - Use Button (focusable, VoiceOver-ready, touch-friendly) instead of Text + .onTapGesture.
//   - Never push/pop NSCursor in .onHover without disappearance safety (causes stuck cursors);
//     prefer SwiftUI .pointerStyle(_:) on macOS 15+ or system button behaviors.

struct MultiModalInputView: View {
    @FocusState private var focusedRow: Int?
    @State private var hoveredRow: Int?
    @State private var selectedRow: Int? = 0
    @State private var canvasPoint: CGPoint?

    private let rows = ["Summary", "Metrics", "Exports"]

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            // 1. Multi-modal interactive row: works via Pointer, Keyboard (Tab/Return), and Touch.
            VStack(spacing: 6) {
                ForEach(rows.indices, id: \.self) { index in
                    let isActive = hoveredRow == index || focusedRow == index || selectedRow == index
                    HStack {
                        Button {
                            selectedRow = index
                        } label: {
                            HStack {
                                Text(rows[index])
                                    .font(.body)
                                    .foregroundStyle(.primary)
                                Spacer()
                            }
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .focused($focusedRow, equals: index)

                        // Reveal secondary action on hover, keyboard focus, OR active selection
                        // (so touch and keyboard-only users can always reach it).
                        if isActive {
                            Button {
                                // Secondary action
                            } label: {
                                Image(systemName: "ellipsis.circle")
                            }
                            .buttonStyle(.borderless)
                            .accessibilityLabel("More actions for \(rows[index])")
                            .help("More Actions")
                        }
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                    .background(
                        isActive ? Color.accentColor.opacity(0.12) : Color.clear,
                        in: RoundedRectangle(cornerRadius: 8, style: .continuous)
                    )
                    .onHover { hovering in
                        hoveredRow = hovering ? index : (hoveredRow == index ? nil : hoveredRow)
                    }
                }
            }
            .focusSection()

            // 2. High-precision continuous pointer tracking for canvas/drawing tools.
            ZStack {
                RoundedRectangle(cornerRadius: 10, style: .continuous)
                    .fill(Color(nsColor: .controlBackgroundColor))
                    .overlay(
                        RoundedRectangle(cornerRadius: 10, style: .continuous)
                            .stroke(Color(nsColor: .separatorColor), lineWidth: 1)
                    )

                if let point = canvasPoint {
                    Circle()
                        .fill(Color.accentColor)
                        .frame(width: 8, height: 8)
                        .position(point)
                        .accessibilityHidden(true)
                } else {
                    Text("Precision Canvas")
                        .font(.callout)
                        .foregroundStyle(.secondary)
                }
            }
            .frame(width: 240, height: 140)
            .onContinuousHover { phase in
                switch phase {
                case .active(let location):
                    canvasPoint = location
                case .ended:
                    canvasPoint = nil
                }
            }
            .accessibilityLabel("Precision drawing canvas")
        }
        .padding(20)
    }
}
