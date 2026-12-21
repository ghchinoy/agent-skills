import SwiftUI

// MARK: - Two-Layer Liquid Glass & Materials Pattern (macOS 26+)
//
// HIG Rule:
//   - Content Layer: standard materials, semantic system backgrounds, lists, documents.
//   - Control/Navigation Layer: Liquid Glass floating above content (sidebars, toolbars,
//     floating action bars). Never nest glass-on-glass or apply glass to content rows.

struct MediaWorkspaceView: View {
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency
    @Environment(\.colorSchemeContrast) private var contrast
    @State private var selectedItem: String? = "Overview"
    @State private var isPlaying = false
    @Namespace private var glassNamespace

    private let items = ["Overview", "Timeline", "Assets", "Exports"]

    var body: some View {
        NavigationSplitView {
            // System sidebar adopts Liquid Glass automatically — do NOT paint an opaque
            // custom background over it.
            List(items, id: \.self, selection: $selectedItem) { item in
                Label(item, systemImage: "doc.text")
            }
            .navigationTitle("Workspace")
        } detail: {
            ZStack(alignment: .bottom) {
                // Content Layer: uses semantic background and lets scroll edge effects
                // interact cleanly with the toolbar and floating control bar.
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        Text(selectedItem ?? "Select an Item")
                            .font(.largeTitle)
                            .foregroundStyle(.primary)

                        Text("Primary document content belongs in the content layer using semantic colors and standard surfaces.")
                            .font(.body)
                            .foregroundStyle(.secondary)

                        ForEach(1..<12, id: \.self) { index in
                            ContentCard(index: index, highContrast: contrast == .increased)
                        }
                    }
                    .padding(24)
                    .padding(.bottom, 72)
                }
                .background(Color(nsColor: .windowBackgroundColor))

                // Control Layer: floating transport controls above scrolling content.
                FloatingTransportBar(
                    isPlaying: $isPlaying,
                    reduceTransparency: reduceTransparency,
                    namespace: glassNamespace
                )
                .padding(.bottom, 16)
            }
        }
    }
}

private struct ContentCard: View {
    let index: Int
    let highContrast: Bool

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 4) {
                Text("Section \(index)")
                    .font(.headline)
                Text("Standard surface — never use Liquid Glass on scrolling content rows.")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
            Spacer()
        }
        .padding(14)
        .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 10, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: 10, style: .continuous)
                .stroke(
                    Color(nsColor: .separatorColor),
                    lineWidth: highContrast ? 1.5 : 0.5
                )
        )
    }
}

private struct FloatingTransportBar: View {
    @Binding var isPlaying: Bool
    let reduceTransparency: Bool
    let namespace: Namespace.ID

    var body: some View {
        Group {
            if #available(macOS 26.0, *), !reduceTransparency {
                // Group sibling glass controls inside GlassEffectContainer so they blend
                // and animate cleanly without glass-on-glass artifacts.
                GlassEffectContainer(spacing: 12) {
                    HStack(spacing: 10) {
                        Button {
                            isPlaying.toggle()
                        } label: {
                            Image(systemName: isPlaying ? "pause.fill" : "play.fill")
                        }
                        .accessibilityLabel(isPlaying ? "Pause Playback" : "Start Playback")
                        .help(isPlaying ? "Pause" : "Play")
                        .buttonStyle(.glassProminent)
                        .glassEffectID("playback-toggle", in: namespace)

                        Button {
                            // Step forward action
                        } label: {
                            Image(systemName: "forward.frame.fill")
                        }
                        .accessibilityLabel("Next Frame")
                        .help("Next Frame")
                        .buttonStyle(.glass)
                        .glassEffectID("next-frame", in: namespace)
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                }
            } else {
                // Opaque high-contrast fallback when Reduce Transparency is enabled
                // or running on macOS < 26.
                HStack(spacing: 10) {
                    Button {
                        isPlaying.toggle()
                    } label: {
                        Image(systemName: isPlaying ? "pause.fill" : "play.fill")
                    }
                    .accessibilityLabel(isPlaying ? "Pause Playback" : "Start Playback")
                    .help(isPlaying ? "Pause" : "Play")
                    .buttonStyle(.borderedProminent)

                    Button {
                        // Step forward action
                    } label: {
                        Image(systemName: "forward.frame.fill")
                    }
                    .accessibilityLabel("Next Frame")
                    .help("Next Frame")
                    .buttonStyle(.bordered)
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color(nsColor: .controlBackgroundColor), in: Capsule())
                .overlay(Capsule().stroke(Color(nsColor: .separatorColor), lineWidth: 1))
            }
        }
    }
}
