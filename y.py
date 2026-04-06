import requests
from PIL import Image
from io import BytesIO

url = 'http://sjh/hospital/dashboard/sphotos/118.jpg'  # Replace with your local server URL
response = requests.get(url)

if response.status_code == 200:
    image = Image.open(BytesIO(response.content))
    image.show()
else:
    print("Failed to fetch image")