import SwiftUI

/// The few things there are to set.
struct SettingsView: View {
    let library: Library

    private var version: String { Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "" }

    var body: some View {
        Form {
            Section {
                Button("Reset All Permissions") { library.forgetAllSensors() }
                    .disabled(!library.hasAnyAllowedSensors)
            } footer: {
                Text("Every nano app will ask again before it uses the camera, microphone, motion sensors, your location, your steps or the air pressure sensor.")
            }
            Section {
                Link("Privacy", destination: URL(string: "https://ba5eem.github.io/mini-apps/privacy/")!)
                Link("About Bitzy", destination: URL(string: "https://ba5eem.github.io/mini-apps/about/")!)
                LabeledContent("Version", value: version)
            } footer: {
                Text("No ads, no tracking and no account. Nano apps run on this iPhone and can’t go online.")
            }
        }
        .navigationTitle("Settings")
        .navigationBarTitleDisplayMode(.inline)
    }
}
