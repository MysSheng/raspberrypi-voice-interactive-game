import threading
import time
from aiy.board import Board
from aiy.voice.audio import AudioFormat, record_file

Lab = AudioFormat(sample_rate_hz=16000,
                  num_channels=1,
                  bytes_per_sample=2)

class AutoRecordThread(threading.Thread):
    """
    Threaded recording without button press:
      - Starts recording immediately when thread starts
      - Records for a fixed duration (in seconds) or until stop() is called
      - Saves to self.filename
    """
    def __init__(self, filename="recording.wav", duration=5.0):
        super().__init__(daemon=True)
        self.filename = filename
        self.duration = duration
        self._abort = threading.Event()

    def run(self):
        end_time = time.monotonic() + self.duration

        def _wait():
            # Block until time is up or stop() is called
            while not self._abort.is_set() and time.monotonic() < end_time:
                time.sleep(0.05)          # sleep a little to yield CPU
            # simply return; no value needed

        try:
            record_file(Lab, filename=self.filename, wait=_wait, filetype="wav")
            print(f"Recording saved to {self.filename}")
        except Exception as e:
            print("Recording error:", e)


    def stop(self):
        """Stop recording early."""
        self._abort.set()

# Example usage:
def main():
    print("Starting automatic recording for 10 seconds...")
    recorder = AutoRecordThread(filename="auto.wav", duration=10.0)
    recorder.start()
    
    # Main can do other work here
    for i in range(10):
        print(f"Main working... {i+1}")
        time.sleep(1)
    
    # Optionally stop early
    # recorder.stop()
    recorder.join()
    print("Recording thread finished.")

if __name__ == "__main__":
    main()
