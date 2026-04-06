import urllib.request
import json
import ssl

def send_notification(xurl,email,sname,xsid,xdate,xstatus,xtim,xmode,xlate):
    url = xurl  # Change this to your actual URL
    data = {"email": f"{email}", "sname": f"{sname}", "sid": f"{xsid}", "xdate" : f"{xdate}", "xstatus" : f"{xstatus}", "xtim" : f"{xtim}", "xmode" : f"{xmode}", "xlate" : f"{xlate}" }  # Data to send
    '''
    try:
        response = requests.post(url, json=data)  # Sending JSON data
        print("Response:", response.text)
    except requests.exceptions.RequestException as e:
        print(f"Error : {e}")
    ## to send like forms submission
    encoded_data = urllib.parse.urlencode(data).encode("utf-8")  # Encode data
    
    ssl._create_default_https_context = ssl._create_unverified_context

    req = urllib.request.Request(url, data=encoded_data, method="POST")  # Create request object

    with urllib.request.urlopen(req) as response:
        result = response.read().decode("utf-8")  # Read and decode response
        print("Response:", result)
    '''    
    context = ssl._create_unverified_context()
       
    json_data = json.dumps(data).encode("utf-8")  # Convert dictionary to JSON and encode

    headers = {"Content-Type": "application/json"}  # Set headers

    req = urllib.request.Request(url, data=json_data, headers=headers, method="POST")
    
    with urllib.request.urlopen(req,context=context) as response:
        result = response.read().decode("utf-8")
        print("Response:", result)