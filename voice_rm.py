from faster_whisper import WhisperModel
import psutil
#文字起こしと文字起こしデータの保存
def main(audio_path) -> None:
    physical_cores = psutil.cpu_count(logical=False) or 4
    if audio_path:
        model = WhisperModel(
            "medium",
            device="cpu",
            cpu_threads = physical_cores,
            compute_type="int8",
        )
        
        segments, info = model.transcribe(
            audio_path,
            language="ja",
            beam_size=5,
            vad_filter=True,
            vad_parameters=dict(threshold=0.2, min_silence_duration_ms=500),
            no_speech_threshold=0.9,
            log_prob_threshold=-1.5
        )
        text = "\n".join(s.text for s in segments)
        return text
    else:
        return "None"

if __name__ == "__main__":
    main()