import requests
import xml.etree.ElementTree as ET

def fetch_google_news():
    # Fetch the RSS feed
    rss_url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    response = requests.get(rss_url)
    rss_feed = response.content
    #print(rss_feed)
    
    # Parse the RSS feed
    root = ET.fromstring(rss_feed)
    #print(root)
    
    # Extract news items
    news_items = []
    for item in root.findall(".//item"):
        title = item.find("title").text
        link = item.find("link").text
        pub_date = item.find("pubDate").text
        news_items.append({"title": title, "link": link, "pub_date": pub_date})

    return news_items

'''
# Fetch and display the news
news_items = fetch_google_news()
#print(news_items)

for news in news_items:
    #print(news)
    print(f"Title: {news['title']}")
    print(f"Link: {news['link']}")
    print(f"Published Date: {news['pub_date']}")
    print("-" * 40)
'''