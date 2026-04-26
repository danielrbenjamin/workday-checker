
import requests
from credentials import NTFY_TOPIC, NTFY_EMAIL, NTFY_TOKEN


def sendNotification(title, content):
    if NTFY_TOPIC:
        try:
            headers = {
                "Title": str(title),
                "Priority": "default"
            }
            if NTFY_EMAIL:
                headers["Email"] = str(NTFY_EMAIL)
            
            # Add authentication if token is available
            if NTFY_TOKEN:
                headers["Authorization"] = f"Bearer {NTFY_TOKEN}"
            
            # Convert content to string if it's not already
            message_body = str(content) if not isinstance(content, str) else content
            message = f"{title}\n\n{message_body}"
            
            print(f"Sending notification - Title: {title}")
            print(f"Content length: {len(message)} chars")
            
            response = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=message,
                headers=headers
            )
            response.raise_for_status()
            print("Notification sent successfully")
        except requests.exceptions.RequestException as e:
            print(f"Failed to send notification: {e}")
            print(f"Response status: {e.response.status_code if hasattr(e, 'response') else 'N/A'}")
            if hasattr(e, 'response') and e.response.text:
                print(f"Response body: {e.response.text}")
    else:
        print("NTFY_TOPIC not configured")


# if __name__=="__main__":
#     sendNotification("workday","test1")