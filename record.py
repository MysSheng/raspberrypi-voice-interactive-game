import threading, wave, pyaudio, time, sys

class PyAudioRecorder(threading.Thread):
    def __init__(self, filename="record.wav",
                 rate=16000, channels=1, sample_format=pyaudio.paInt16,
                 chunk=1024, seconds=None):
        """
        seconds == None → record until .stop() is called
        """
        super().__init__(daemon=True)
        self.filename, self.rate, self.channels = filename, rate, channels
        self.format, self.chunk, self.limit = sample_format, chunk, seconds
        self._stop = threading.Event()

    def run(self):
        p = pyaudio.PyAudio()
        stream = p.open(format=self.format,
                        channels=self.channels,
                        rate=self.rate,
                        input=True,
                        frames_per_buffer=self.chunk)
        frames, start = [], time.monotonic()
        print("▶ recording…  Ctrl-C in main or .stop() to finish")

        try:
            while not self._stop.is_set():
                data = stream.read(self.chunk, exception_on_overflow=False)
                frames.append(data)
                if self.limit and (time.monotonic() - start > self.limit):
                    break
        finally:
            stream.stop_stream(); stream.close(); p.terminate()

            # write WAV
            with wave.open(self.filename, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(p.get_sample_size(self.format))
                wf.setframerate(self.rate)
                wf.writeframes(b''.join(frames))
            print("✔ saved", self.filename)

    def stop(self):
        self._stop.set()
