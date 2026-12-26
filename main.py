import asyncio
import json
import os
import random
import subprocess
import time
import requests
import edge_tts
from gtts import gTTS

FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "1508732285663236")
IG_USER_ID = os.environ.get("IG_USER_ID")
WHATSAPP_NUMBER = "+91 9144515974"
WEBSITE_URL = "vegahex.info"
GRAPH_VERSION = "v27.0"
CLIPS_DIR = "clips"
FINAL_VIDEO = "latest_reel.mp4"
STATE_FILE = "post_state.json"
GITHUB_REPO = "susmita90179-create/sics-auto-videos"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

VOICES = [
    "hi-IN-MadhurNeural",  # Male Voice
    "hi-IN-SwaraNeural",   # Female Voice
]

DESTINATIONS = [
    ("Australia", "ऑस्ट्रेलिया", "international"),
    ("USA", "अमेरिका", "international"),
    ("Canada", "कनाडा", "international"),
    ("UK", "यूके", "international"),
    ("Germany", "जर्मनी", "international"),
    ("France", "फ्रांस", "international"),
    ("Belgium", "बेल्जियम", "international"),
    ("Delhi", "दिल्ली", "domestic"),
    ("Mumbai", "मुंबई", "domestic"),
    ("Bangalore", "बैंगलोर", "domestic"),
]


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"⚠️ Could not read {STATE_FILE}: {e}")
    return {
        "dest_index": -1,
        "voice_index": -1,
        "recent_dests": [],
    }


def save_state(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def pick_next_destination(state: dict) -> tuple[tuple[str, str, str], dict]:
    total = len(DESTINATIONS)
    last_idx = state.get("dest_index", -1)

    if last_idx < 0:
        # First run: pick randomly, then rotate sequentially on future runs
        next_idx = random.randrange(total)
    else:
        # Slight shuffle feel while strictly avoiding immediate repeats
        candidates = [i for i in range(total) if i != last_idx]
        recent = state.get("recent_dests", [])
        fresh = [i for i in candidates if i not in recent[-3:]]
        pool = fresh if fresh else candidates
        next_idx = random.choice(pool)

    recent = state.get("recent_dests", [])
    recent.append(next_idx)
    state["dest_index"] = next_idx
    state["recent_dests"] = recent[-5:]
    return DESTINATIONS[next_idx], state


def pick_next_voice(state: dict) -> tuple[str, str, dict]:
    last_voice_idx = state.get("voice_index", -1)
    if last_voice_idx < 0:
        next_voice_idx = random.randrange(len(VOICES))
    else:
        next_voice_idx = (last_voice_idx + 1) % len(VOICES)

    state["voice_index"] = next_voice_idx
    voice = VOICES[next_voice_idx]
    voice_label = "Male" if "Madhur" in voice else "Female"
    return voice, voice_label, state


def get_clip_by_prefix(prefixes: list[str]) -> str:
    all_mp4 = [f for f in os.listdir(CLIPS_DIR) if f.lower().endswith(".mp4")]
    if not all_mp4:
        raise FileNotFoundError(f"'{CLIPS_DIR}' folder-e kono .mp4 video nei!")

    matched = [
        f for f in all_mp4
        if any(f.lower().startswith(p.lower()) for p in prefixes)
    ]
    chosen = random.choice(matched if matched else all_mp4)
    return os.path.join(CLIPS_DIR, chosen)


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    out = subprocess.check_output(cmd).decode().strip()
    return float(out)


async def _edge_tts_save(text: str, voice: str, output_mp3: str):
    communicate = edge_tts.Communicate(text, voice, rate="+5%")
    await communicate.save(output_mp3)


def generate_tts_safe(text: str, voice: str, output_mp3: str):
    for attempt in range(3):
        try:
            asyncio.run(_edge_tts_save(text, voice, output_mp3))
            if os.path.exists(output_mp3) and os.path.getsize(output_mp3) > 1000:
                return
        except Exception as e:
            print(f"⚠️ edge-tts attempt {attempt + 1} failed: {e}")
            time.sleep(2 + attempt * 2)

    print("🔄 Switching to gTTS (Google Hindi Voice) backup...")
    tts = gTTS(text=text, lang="hi", slow=False)
    tts.save(output_mp3)


def write_textfile(path: str, text: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def build_synced_video(dest_en: str, dest_hi: str, dest_type: str, voice: str, voice_label: str) -> str:
    mention_price = random.choice([True, True, False])
    print(f"🎙️ Voice: {voice_label} ({voice}) | Mention Price: {mention_price}")

    if dest_type == "domestic":
        price_voice = "डोमेस्टिक कूरियर सिर्फ 20 रुपये प्रति किलो से शुरू और इंटरनेशनल 500 रुपये प्रति किलो से शुरू।"
        price_badge = "Domestic Rs.20/kg  |  Int'l Rs.500/kg"
    else:
        price_voice = "इंटरनेशनल कूरियर सिर्फ 500 रुपये प्रति किलो से शुरू और डोमेस्टिक 20 रुपये प्रति किलो से शुरू।"
        price_badge = "Int'l Rs.500/kg  |  Domestic Rs.20/kg"

    bulk_script = (
        f"चाहे छोटा डॉक्यूमेंट हो, घर का सामान हो, या कमर्शियल बल्क शिपमेंट, {price_voice}"
        if mention_price
        else "चाहे छोटा डॉक्यूमेंट हो, घर का सामान हो, या फिर कमर्शियल बल्क शिपमेंट, हम हर तरह के पार्सल सुरक्षित भेजते हैं।"
    )

    scenes = [
        (
            ["pickup"],
            f"क्या आप सिलीगुड़ी से {dest_hi} पार्सल या डॉक्यूमेंट भेजना चाहते हैं? "
            f"सिलीगुड़ी इंटरनेशनल कूरियर सर्विस के साथ पाएं फास्ट डोरस्टेप पिकअप सर्विस।",
        ),
        (
            ["pack"],
            "हमारी टीम हर पार्सल को मजबूती से और पूरी सुरक्षा के साथ पैक करती है, "
            "ताकि आपका सामान बिल्कुल सुरक्षित रहे।",
        ),
        (
            ["warehouse"],
            "हमारे वेयरहाउस में हर शिपमेंट की सही चेकिंग, स्कैनिंग और फास्ट प्रोसेसिंग होती है।",
        ),
        (
            ["bulk"],
            bulk_script,
        ),
        (
            ["flight"],
            f"फास्ट एयर कार्गो और कस्टम क्लीयरेंस सपोर्ट के साथ "
            f"आपका पार्सल समय पर {dest_hi} पहुंचता है।",
        ),
        (
            ["delivery"],
            f"ऑनलाइन लाइव ट्रैकिंग और डोर टू डोर डिलीवरी के लिए आज ही व्हाट्सएप करें "
            f"{WHATSAPP_NUMBER.replace('+91 ', '')} पर। सिलीगुड़ी इंटरनेशनल कूरियर सर्विस।",
        ),
    ]

    write_textfile("txt_title.txt", "SILIGURI INT'L COURIER")
    write_textfile("txt_route.txt", f"Siliguri to {dest_en}")
    write_textfile("txt_price.txt", price_badge)
    write_textfile("txt_phone.txt", f"WhatsApp: {WHATSAPP_NUMBER}")
    write_textfile("txt_web.txt", WEBSITE_URL)

    vf_filters = [
        "scale=720:1280:force_original_aspect_ratio=increase",
        "crop=720:1280",
        "fps=30",
        "format=yuv420p",
        (
            f"drawtext=fontfile={FONT_PATH}:textfile=txt_title.txt:fontcolor=white:fontsize=42:"
            f"box=1:boxcolor=0x002B5B@0.85:boxborderw=15:x=(w-text_w)/2:y=75"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:textfile=txt_route.txt:fontcolor=yellow:fontsize=36:"
            f"box=1:boxcolor=black@0.75:boxborderw=12:x=(w-text_w)/2:y=155"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:textfile=txt_phone.txt:fontcolor=white:fontsize=36:"
            f"box=1:boxcolor=0x008000@0.85:boxborderw=12:x=(w-text_w)/2:y=h-195"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:textfile=txt_web.txt:fontcolor=white:fontsize=26:"
            f"box=1:boxcolor=black@0.75:boxborderw=8:x=(w-text_w)/2:y=h-130"
        ),
    ]

    if mention_price:
        vf_filters.append(
            f"drawtext=fontfile={FONT_PATH}:textfile=txt_price.txt:fontcolor=white:fontsize=28:"
            f"box=1:boxcolor=0xD9381E@0.88:boxborderw=10:x=(w-text_w)/2:y=h-260"
        )

    vf_string = ",".join(vf_filters)
    segment_files = []

    for idx, (prefixes, script_text) in enumerate(scenes):
        clip_path = get_clip_by_prefix(prefixes)
        audio_path = f"scene_{idx}.mp3"
        seg_video = f"scene_{idx}.mp4"

        print(f"🎬 Scene {idx + 1}: {clip_path}")
        generate_tts_safe(script_text, voice, audio_path)
        duration = get_audio_duration(audio_path) + 0.3

        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", clip_path,
            "-i", audio_path,
            "-t", f"{duration:.2f}",
            "-vf", vf_string,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "26",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-ac", "2",
            "-shortest",
            seg_video,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stderr[-1000:])
            raise subprocess.CalledProcessError(res.returncode, cmd)
        segment_files.append(seg_video)
        time.sleep(1)

    with open("concat_list.txt", "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg}'\n")

    concat_cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", "concat_list.txt",
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level", "4.0",
        "-pix_fmt", "yuv420p",
        "-preset", "veryfast",
        "-crf", "26",
        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "44100",
        "-ac", "2",
        "-movflags", "+faststart",
        FINAL_VIDEO,
    ]
    res = subprocess.run(concat_cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[-1000:])
        raise subprocess.CalledProcessError(res.returncode, concat_cmd)
    size_mb = os.path.getsize(FINAL_VIDEO) / (1024 * 1024)
    print(f"✅ Final synced video created: {FINAL_VIDEO} ({size_mb:.2f} MB)")
    return FINAL_VIDEO


def push_video_and_state_to_github(video_path: str, state_path: str) -> str:
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "github-actions[bot]@users.noreply.github.com"], check=True)
    files_to_add = [video_path]
    if os.path.exists(state_path):
        files_to_add.append(state_path)
    subprocess.run(["git", "add", "-f", *files_to_add], check=True)
    subprocess.run(["git", "commit", "-m", "Update latest reel and rotation state"], check=True)
    subprocess.run(["git", "pull", "--rebase", "origin", "HEAD"], check=False)
    subprocess.run(["git", "push"], check=True)

    commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    raw_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{commit_sha}/{video_path}"
    print(f"🔗 GitHub Public Video URL: {raw_url}")
    time.sleep(5)
    return raw_url


def build_caption(destination: str, dest_type: str) -> str:
    clean_dest = destination.replace(" ", "")
    service_label = "Domestic Courier" if dest_type == "domestic" else "International Courier"
    return (
        f"Siliguri to {destination} Fast & Safe {service_label} Service! ✈️📦\n\n"
        f"Door-to-door parcel & document delivery from Siliguri to {destination} "
        f"with full tracking and customs support by Siliguri International Courier Service.\n\n"
        f"💰 Domestic starts from ₹20/kg | International starts from ₹500/kg\n"
        f"📞 WhatsApp / Book now: {WHATSAPP_NUMBER}\n"
        f"🌐 https://{WEBSITE_URL}/\n\n"
        f"#SiliguriTo{clean_dest} #SiliguriInternationalCourier #SiliguriCourier "
        f"#InternationalCourier #CourierServiceSiliguri #NorthBengal #SiliguriBusiness "
        f"#ParcelDelivery #AirCargo #WorldwideShipping #ExportFromIndia "
        f"#DoorToDoorDelivery #ShippingTo{clean_dest} #ViralReels #ReelsIndia"
    )


def post_to_facebook_page(video_path: str, caption: str) -> str:
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as video_file:
        resp = requests.post(
            url,
            data={
                "access_token": FB_ACCESS_TOKEN,
                "description": caption,
            },
            files={"source": video_file},
            timeout=180,
        )
    resp.raise_for_status()
    video_id = resp.json().get("id")
    print(f"✅ Facebook Page post successful! Video ID: {video_id}")
    return video_id


def post_to_instagram_reels(public_video_url: str, caption: str) -> str:
    if not IG_USER_ID:
        print("⚠️ IG_USER_ID not set, skipping Instagram post.")
        return ""

    create_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media"
    create_resp = requests.post(
        create_url,
        data={
            "media_type": "REELS",
            "video_url": public_video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )
    if not create_resp.ok:
        raise RuntimeError(f"Instagram container creation failed: {create_resp.text}")
    creation_id = create_resp.json()["id"]

    status_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{creation_id}"
    finished = False
    for i in range(30):
        status_resp = requests.get(
            status_url,
            params={"fields": "status_code,status", "access_token": FB_ACCESS_TOKEN},
            timeout=30,
        )
        status_resp.raise_for_status()
        data = status_resp.json()
        status_code = data.get("status_code")
        print(f"⏳ IG status ({i + 1}/30): {status_code}")
        if status_code == "FINISHED":
            finished = True
            break
        if status_code == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {data}")
        time.sleep(10)

    if not finished:
        raise RuntimeError("Instagram video processing timed out (not FINISHED).")

    publish_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media_publish"
    publish_resp = requests.post(
        publish_url,
        data={
            "creation_id": creation_id,
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )
    if not publish_resp.ok:
        raise RuntimeError(f"Instagram publish failed: {publish_resp.text}")
    media_id = publish_resp.json().get("id")
    print(f"✅ Instagram Reels post successful! Media ID: {media_id}")
    return media_id


if __name__ == "__main__":
    state = load_state()
    (dest_en, dest_hi, dest_type), state = pick_next_destination(state)
    voice, voice_label, state = pick_next_voice(state)
    save_state(state)

    print(f"📍 Destination: Siliguri to {dest_en} ({dest_type})")

    video_path = build_synced_video(dest_en, dest_hi, dest_type, voice, voice_label)
    caption = build_caption(dest_en, dest_type)

    post_to_facebook_page(video_path, caption)
    public_url = push_video_and_state_to_github(video_path, STATE_FILE)
    post_to_instagram_reels(public_url, caption)
