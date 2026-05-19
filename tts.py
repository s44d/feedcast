import os
import soundfile as sf
from kokoro_onnx import Kokoro

_kokoro: Kokoro | None = None

def _get_kokoro() -> Kokoro:
    global _kokoro
    if _kokoro is None:
        _kokoro = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    return _kokoro

def generate_podcast(summaries: list[dict], output_file: str = "output/podcast.wav") -> None:
    intro = "Hello and welcome to your daily tech news podcast.\n\n"
    body = ""
    for i, s in enumerate(summaries, 1):
        body += f"Article {i}: {s['title']}.\n{s['summary']}\n\n"
    outro = "That's all for today. See you tomorrow."

    full_text = intro + body + outro
    print("\nPodcast text:")
    print(full_text)

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    print("\nGenerating audio...")
    kokoro = _get_kokoro()
    samples, sample_rate = kokoro.create(
        full_text,
        voice="af_heart",
        speed=1.0,
        lang="en-us"
    )
    sf.write(output_file, samples, sample_rate)
    print(f"Podcast generated: {output_file}")

if __name__ == "__main__":
    summaries = [
        {
            "title": "Test Article",
            "summary": "This is a test summary to verify the TTS pipeline works correctly."
        }
    ]
    generate_podcast(summaries)
