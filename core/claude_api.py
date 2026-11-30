from openai import OpenAI
from settings import API_KEY, BASE_URL

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

def send_message(model, message):
    response = client.chat.completions.create(
        model=model,
        messages=message
    )

    return response.choices[0].message.content