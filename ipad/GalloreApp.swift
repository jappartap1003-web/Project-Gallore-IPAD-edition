import SwiftUI
import Network
import CryptoKit

@MainActor
final class GalloreClient: ObservableObject {
    @Published var status = "Enter your PC's local IP address."
    @Published var isBusy = false
    @Published var lastResult = ""

    private var connection: NWConnection?

    func runTest(host: String) {
        let cleanHost = host.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let port = NWEndpoint.Port(rawValue: 47821),
              !cleanHost.isEmpty else {
            status = "Enter a valid PC address first."
            return
        }

        connection?.cancel()
        isBusy = true
        lastResult = ""
        status = "Connecting to the PC..."

        let newConnection = NWConnection(
            host: NWEndpoint.Host(cleanHost),
            port: port,
            using: .tcp
        )
        connection = newConnection

        newConnection.stateUpdateHandler = { [weak self] state in
            Task { @MainActor in
                switch state {
                case .ready:
                    self?.status = "Connected. Waiting for a task..."
                    self?.receiveTask(on: newConnection)
                case .failed(let error):
                    self?.finish(message: "Connection failed: \(error.localizedDescription)")
                case .cancelled:
                    break
                default:
                    break
                }
            }
        }

        newConnection.start(queue: .global(qos: .userInitiated))
    }

    private func receiveTask(on connection: NWConnection) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 4096) {
            [weak self] data, _, _, error in
            Task { @MainActor in
                guard let self else { return }
                if let error {
                    self.finish(message: "Couldn't read the task: \(error.localizedDescription)")
                    return
                }
                guard let data,
                      let line = String(data: data, encoding: .utf8),
                      let taskData = line.split(separator: "\n", maxSplits: 1).first,
                      let task = try? JSONSerialization.jsonObject(with: Data(taskData.utf8)) as? [String: Any],
                      task["type"] as? String == "hash_batch",
                      let count = task["count"] as? Int,
                      (1...200_000).contains(count) else {
                    self.finish(message: "The PC sent a task Gallore doesn't recognize.")
                    return
                }

                self.status = "Working on \(count.formatted()) hashes..."
                self.processHashes(count: count, connection: connection)
            }
        }
    }

    private func processHashes(count: Int, connection: NWConnection) {
        var combined = Data()
        for number in 0..<count {
            let input = Data("ProjectGallore-\(number)".utf8)
            combined.append(contentsOf: SHA256.hash(data: input))
        }

        let checksum = SHA256.hash(data: combined)
            .map { String(format: "%02x", $0) }
            .joined()

        let reply: [String: Any] = [
            "type": "hash_batch_result",
            "count": count,
            "checksum": checksum
        ]

        do {
            var line = try JSONSerialization.data(withJSONObject: reply)
            line.append(0x0A)
            connection.send(content: line, completion: .contentProcessed { [weak self] error in
                Task { @MainActor in
                    if let error {
                        self?.finish(message: "Couldn't send the result: \(error.localizedDescription)")
                    } else {
                        self?.lastResult = checksum
                        self?.finish(message: "Test complete. The iPad sent its result to the PC.")
                    }
                }
            })
        } catch {
            finish(message: "Couldn't prepare the result.")
        }
    }

    private func finish(message: String) {
        status = message
        isBusy = false
        connection?.cancel()
        connection = nil
    }
}

struct ContentView: View {
    @StateObject private var client = GalloreClient()
    @State private var pcAddress = ""

    var body: some View {
        VStack(spacing: 18) {
            Image(systemName: "ipad.and.arrow.forward")
                .font(.system(size: 42))
                .foregroundStyle(.blue)

            Text("Project Gallore")
                .font(.largeTitle.bold())

            Text("iPad task-offloading test")
                .foregroundStyle(.secondary)

            TextField("PC local IP address", text: $pcAddress)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .keyboardType(.decimalPad)
                .textFieldStyle(.roundedBorder)

            Button {
                client.runTest(host: pcAddress)
            } label: {
                Text(client.isBusy ? "Working..." : "Run test")
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)
            .disabled(client.isBusy)

            Text(client.status)
                .multilineTextAlignment(.center)

            if !client.lastResult.isEmpty {
                Text("Result checksum")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Text(client.lastResult)
                    .font(.system(.caption, design: .monospaced))
                    .textSelection(.enabled)
            }

            Spacer()
            Text("Prototype build • Local network only")
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .padding(28)
        .frame(maxWidth: 520)
    }
}

@main
struct GalloreApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
