
import requests
from credentials import ntfy_topic, ntfy_email


def sendNotification(title, content):
    if ntfy_topic:
        try:
            headers = {
                "Title": title,
                "Priority": "default"
            }
            if ntfy_email:
                headers["Email"] = ntfy_email
            
            response = requests.post(
                f"https://ntfy.sh/{ntfy_topic}",
                data=f"{title}\n\n{content}".encode('utf-8'),
                headers=headers
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            print(f"Failed to send notification: {e}")
    else:
        print("ntfy_topic not configured")


# if __name__=="__main__":
#     sendNotification("workday","test1")