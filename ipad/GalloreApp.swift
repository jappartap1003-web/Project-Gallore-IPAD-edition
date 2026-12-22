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
        guard !cleanHost.isEmpty,
              let port = NWEndpoint.Port(rawValue: 47821) else {
            status = "Enter your PC's local IP address first."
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
                    self?.receiveLine(on: newConnection, buffer: Data())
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

    // TCP is a stream, so one receive call is not guaranteed to contain a
    // whole message. Keep reading until the newline that ends the JSON task.
    private func receiveLine(on connection: NWConnection, buffer: Data) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 4096) {
            [weak self] data, _, isComplete, error in
            Task { @MainActor in
                guard let self else { return }
                var received = buffer
                if let data {
                    received.append(data)
                }

                if let newline = received.firstIndex(of: 0x0A) {
                    let line = received[..<newline]
                    self.handleTask(Data(line), connection: connection)
                    return
                }

                if let error {
                    self.finish(message: "Couldn't read the task: \(error.localizedDescription)")
                    return
                }
                if isComplete || received.count > 4096 {
                    self.finish(message: "The PC closed the connection or sent an oversized task.")
                    return
                }

                self.receiveLine(on: connection, buffer: received)
            }
        }
    }

    private func handleTask(_ data: Data, connection: NWConnection) {
        guard
            let task = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
            task["type"] as? String == "hash_batch",
            let count = task["count"] as? Int,
            (1...200_000).contains(count)
        else {
            finish(message: "The PC sent a task Gallore doesn't recognize.")
            return
        }

        status = "Working on \(count.formatted()) hashes..."

        // Do the CPU work away from the main UI thread so the app stays responsive.
        Task.detached(priority: .userInitiated) { [weak self] in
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
                connection.send(content: line, completion: .contentProcessed { error in
                    Task { @MainActor in
                        if let error {
                            self?.finish(message: "Couldn't send the result: \(error.localizedDescription)")
                        } else {
                            self?.lastResult = checksum
                            self?.finish(message: "Test complete. The PC will verify the result.")
                        }
                    }
                })
            } catch {
                await MainActor.run {
                    self?.finish(message: "Couldn't prepare the result.")
                }
            }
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
