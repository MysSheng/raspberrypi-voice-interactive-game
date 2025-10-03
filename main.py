import Adafruit_SSD1306
from PIL import Image, ImageDraw, ImageFont
import RPi.GPIO as GPIO
import time
import math
import threading
import subprocess
import base64
import requests
import faulthandler, signal
faulthandler.enable()  # prints a Python back-trace if the process segfaults
import csv
import random
import argparse
from mi2s_tts import TTSClient
from aiy_record import AutoRecordThread

GPIO_TRIGGER = 23
GPIO_ECHO = 24
STEPPER_PINS = [17,18,27,22]
CSV_PATH = "country_quiz.csv"  

GPIO.setmode(GPIO.BCM)

GPIO.setup(GPIO_TRIGGER, GPIO.OUT)
GPIO.setup(GPIO_ECHO, GPIO.IN)

for pin in STEPPER_PINS:
    GPIO.setup(pin,GPIO.OUT)
    GPIO.output(pin, GPIO.LOW)

def get_distance():   
    GPIO.output(GPIO_TRIGGER, True)
    time.sleep(0.00001)
    GPIO.output(GPIO_TRIGGER, False)

    startTime = time.time()
    endTime = time.time()
    while GPIO.input(GPIO_ECHO) == 0:
        startTime = time.time()
    while GPIO.input(GPIO_ECHO) == 1:
        endTime = time.time()

    timeElapsed = endTime - startTime
    distance = (timeElapsed*34300) / 2
    
    return distance

def display_setup():

    disp = Adafruit_SSD1306.SSD1306_128_32(rst = 0)

    disp.begin()
    disp.clear()
    disp.display()

    return disp

def display_starting_scene(disp):

    width = disp.width
    height = disp.height
    image = Image.new('1', (width, height))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("./ARIALUNI.TTF", 12)

    text = '歡迎來到國家知識大挑戰!   將你的手放在感應器前以開始挑戰~'
    bbox = draw.textbbox((0, 0), text, font=font)
    maxwidth = bbox[2] - bbox[0]
    
    # Set animation and sine wave parameters.
    amplitude = height/5
    offset = height/2 - 4
    velocity = -9
    startpos = width

    # setup audio player
    stop_event = threading.Event()
    player = threading.Thread(
        target=play_wav,
        args=(r"startup.wav", stop_event),
        daemon=True
    )
    player.start()
    # setup oled player
    pos = startpos
    while True:
        # 以黑色填滿整個影像緩衝區以清除之前的內容
        draw.rectangle((0, 0, width, height), outline=0, fill=0)
        
        # 從目前的位置開始繪製每個字元，根據正弦波調整垂直位置
        x = pos
        for i, c in enumerate(text):
            # 若字元右側超過螢幕範圍則停止繪製
            if x > width:
                break
            
            # 若字元左側已經超出螢幕，則跳過此字元
            if x < -10:
                bbox_char = draw.textbbox((0, 0), c, font=font)
                char_width = bbox_char[2] - bbox_char[0]
                x += char_width
                continue
            
            # 計算正弦偏移後的 y 座標
            y = offset + math.floor(amplitude * math.sin(x / float(width) * 2.0 * math.pi))
            
            # 繪製字元
            draw.text((x, y), c, font=font, fill=255)
            
            # 根據字元寬度，更新 x 座標
            bbox_char = draw.textbbox((0, 0), c, font=font)
            char_width = bbox_char[2] - bbox_char[0]
            x += char_width
        
        # 將影像緩衝區顯示到 OLED
        disp.image(image)
        disp.display()
        
        # 更新起始位置
        pos += velocity
        # 當文字完全滾動出螢幕左側後，從右側重新開始
        if pos < -maxwidth:
            pos = startpos
            stop_event = threading.Event()
            player = threading.Thread(
                target=play_wav,
                args=(r"startup.wav", stop_event),
                daemon=True
            )
            player.start()
        
        # 暫停一會兒再繪製下一幀
        time.sleep(0.1)

        distance = get_distance()
        print(distance)
        if distance < 5:
            stop_event.set()
            player.join()
            break

def play_wav_loop(path, stop_event):
    while not stop_event.is_set():
        # launch aplay
        proc = subprocess.Popen(["aplay", path])
        # wait in small chunks so we can break early
        while proc.poll() is None:
            if stop_event.is_set():
                proc.terminate()
                return
            time.sleep(0.1)

def play_wav(path, stop_event):
    # launch aplay
    proc = subprocess.Popen(["aplay", path])
    # wait in small chunks so we can break early
    while proc.poll() is None:
        if stop_event.is_set():
            proc.terminate()
            return
        time.sleep(0.1)

def generate_display_texts(text, *args):

    if len(args) < 2:
        FONT_SIZE = 15
    elif len(args) == 2:
        FONT_SIZE = 10
    else:
        FONT_SIZE = 8
    disp.clear()

    width = disp.width
    height = disp.height

    # 1 bit pixel
    image = Image.new('1', (width, height))
    # Create a new image (all black) with the binary mode

    draw = ImageDraw.Draw(image)
    # Create an object that can be used to draw in the given image

    font = ImageFont.truetype("./ARIALUNI.TTF", FONT_SIZE)

    draw.rectangle((0, 0, width, height), outline = 0, fill = 0)
    
    draw.text((0, 0), text, font = font, fill = 255)

    if len(args) > 0:
        for i, item in enumerate(args):
            draw.text((0, (i + 1) * FONT_SIZE-1), item, font = font, fill = 255)

    return image

def record_wav(path, seconds, stop_evt):
    cmd = ["arecord", "-D", "plughw:1,0", "-f", "S16_LE",
           "-r", "48000", "-c", "1", "-d", str(seconds), path]
    proc = subprocess.Popen(cmd)
    while proc.poll() is None:
        if stop_evt.is_set():
            proc.terminate()
            break
        time.sleep(0.1)

def asr(file_path):
    url = 'http://140.116.245.149:5002/proxy'

    with open(file_path, 'rb') as file:
        raw_audio = file.read()

        audio_data = base64.b64encode(raw_audio)
        data = {
            'lang': 'STT for course',
            'token': '2025@ME@asr',
            'audio': audio_data.decode()
        }
        response = requests.post(url, data=data)

    if response.status_code == 200:
        data = response.json()
        return data['sentence']
    else:
        data = response.json()
        print(data)
        print(f"錯誤信息: {data['error']}")

def tts(text):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--language",
        type=str,
        default="chinese",
        help="Language to be synthesized, chinese or taiwanese or hakka.",
    )
    parser.add_argument(
        "--model", type=str, default="M04", help="HTS synthesis model name."
    )
    parser.add_argument(
        "--text", type=str, default=text, help="Text to be synthesized."
    )

    args = parser.parse_args()
    tts_client = TTSClient()
    tts_client.set_language(language=args.language, model=args.model)
    tts_client.askForService(args.text)

def ask_question(disp):
    # random a question
    with open("questions.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    question = random.choice(rows)
    # broadcast question
    if question["type"] == "text":
        image = generate_display_texts('', question["content"], '')
        tts(question["content"])
        proc = subprocess.Popen(["aplay", "output.wav"])
    else:
        proc = subprocess.Popen(["aplay", "image_q.wav"])
        image = Image.open(question["content"]).convert('1')
    recorder = AutoRecordThread(filename="random.wav", duration=10.0)
    recorder.start()
    # start timer
    worker = threading.Thread(
        target=start_timer,
        daemon=True
    )
    worker.start()
    while True:
        disp.image(image)
        disp.display()
        if not worker.is_alive():
            break
        time.sleep(0.1)
    proc = subprocess.Popen(["aplay", "timesup.wav"])
    for i in range(0, 7):
        image = generate_display_texts('時間到!')
        disp.image(image)
        disp.display()
        time.sleep(0.1)
    recorder.join()
    print("Recording thread finished.")
    result = asr("random.wav")
    print(result)
    if (result.find(question["answer"]) != -1):
        proc = subprocess.Popen(["aplay", "correct.wav"])
        for i in range(0, 10):
            image = generate_display_texts('回答正確!')
            disp.image(image)
            disp.display()
            time.sleep(0.1)
        return 1
    else:
        tts(f'回答錯誤正確答案{question["answer"]}')
        proc = subprocess.Popen(["aplay", "output.wav"])
        for i in range(0, 20):
            image = generate_display_texts('回答錯誤...', '正確答案:', f'{question["answer"]}')
            disp.image(image)
            disp.display()
            time.sleep(0.1)
        return 0

def start_timer():
    SEQUENCE = [[1, 0, 0, 0], 
            [1, 1, 0, 0],
            [0, 1, 1, 0],
            [0, 0, 1, 1]]
    SEQUENCE_COUNT = len(SEQUENCE)
    PINS_COUNT = len(STEPPER_PINS)
    
    sequence_index = 0
    direction = 1
    steps = 0

    for i in range (0, 33 * 64):
        for pin in range(0, PINS_COUNT):
            GPIO.output(STEPPER_PINS[pin], SEQUENCE[sequence_index][pin])
 
        steps += direction 
        sequence_index += direction
        sequence_index %= SEQUENCE_COUNT

        time.sleep(10/(32*64))

if __name__ == '__main__':
    try:
        disp = display_setup()
        display_starting_scene(disp)
        correct = 0
        for q_num in range(1, 11):
            tts(f'第{q_num}題:')
            proc = subprocess.Popen(["aplay", "output.wav"])
            for i in range(0, 7):
                image = generate_display_texts(f'第{q_num}題:')
                disp.image(image)
                disp.display()
                time.sleep(0.1)
            correct += ask_question(disp)
        tts(f'挑戰完成!答對{correct}題')
        proc = subprocess.Popen(["aplay", "output.wav"])
        while True:
            image = generate_display_texts('挑戰完成!', f'答對{correct}題')
            disp.image(image)
            disp.display()
            time.sleep(0.1)
    except: 
        print("something ended this program")
    finally:
        GPIO.cleanup()
        disp.clear()
        disp.display()