import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

MODEL = "gemini-3.5-flash"
MAX_TRIES = 3
WAIT_SECONDS = 5


def ask_about_image(image_bytes, mime_type, prompt):
    client = genai.Client()

    for attempt in range(1, MAX_TRIES + 1):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ],
            )
            return response.text or ""
        except errors.ServerError:
            if attempt == MAX_TRIES:
                raise
            time.sleep(WAIT_SECONDS)