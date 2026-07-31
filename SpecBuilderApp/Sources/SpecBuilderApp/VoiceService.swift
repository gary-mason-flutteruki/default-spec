import AVFoundation
import Speech
import SwiftUI

/// Handles microphone recording via AVAudioEngine and on-device transcription
/// via SFSpeechRecognizer. All processing is local — no audio data leaves the machine.
@MainActor
final class VoiceService: NSObject, ObservableObject {

    @Published var isRecording    = false
    @Published var isTranscribing = false
    @Published var errorMessage   : String?

    private var audioEngine    = AVAudioEngine()
    private var recognitionReq : SFSpeechAudioBufferRecognitionRequest?
    private var recognitionTask: SFSpeechRecognitionTask?
    private let speechRecognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US"))

    // MARK: - Permissions

    func requestPermissions() async -> Bool {
        let speechAuth = await withCheckedContinuation { cont in
            SFSpeechRecognizer.requestAuthorization { status in
                cont.resume(returning: status == .authorized)
            }
        }
        return speechAuth
    }

    // MARK: - Recording lifecycle

    func startRecording(onPartialResult: @escaping @MainActor (String) -> Void) async {
        guard let recognizer = speechRecognizer, recognizer.isAvailable else {
            errorMessage = "Speech recognizer is not available on this device."
            return
        }

        let granted = await requestPermissions()
        guard granted else {
            errorMessage = "Microphone or speech recognition permission denied.\n\nGrant access in System Settings → Privacy & Security."
            return
        }

        let req = SFSpeechAudioBufferRecognitionRequest()
        req.shouldReportPartialResults = true
        req.requiresOnDeviceRecognition = true
        recognitionReq = req

        let inputNode = audioEngine.inputNode
        let format    = inputNode.outputFormat(forBus: 0)
        inputNode.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, _ in
            req.append(buffer)
        }

        recognitionTask = recognizer.recognitionTask(with: req) { [weak self] result, error in
            guard let self else { return }
            Task { @MainActor in
                if let result {
                    onPartialResult(result.bestTranscription.formattedString)
                }
                if let error {
                    self.errorMessage = "Transcription error: \(error.localizedDescription)"
                    self.stopRecording()
                }
            }
        }

        do {
            try audioEngine.start()
            isRecording = true
        } catch {
            errorMessage = "Could not start audio engine: \(error.localizedDescription)"
            stopRecording()
        }
    }

    func stopRecording() {
        audioEngine.inputNode.removeTap(onBus: 0)
        audioEngine.stop()
        recognitionReq?.endAudio()
        recognitionReq  = nil
        recognitionTask = nil
        isRecording     = false
        isTranscribing  = false
    }
}
