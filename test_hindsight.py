
import os
import pandas as pd

from dotenv import load_dotenv
from hindsight_client import Hindsight

# Load API credentials
load_dotenv()

# Connect to Hindsight
client = Hindsight(
    base_url=os.getenv("HINDSIGHT_BASE_URL"),
    api_key=os.getenv("HINDSIGHT_API_KEY")
)

BANK_ID = "memora-feedback"

try:
    # Read one real customer review
    df = pd.read_csv("data/memora_feedback.csv")

    review = df.iloc[0]

    content = f"""
    Product: {review['product']}
    Date: {review['date']}
    Customer Review: {review['feedback']}
    Rating: {review['rating']}
    """

    # RETAIN: Store the customer review
    client.retain(
        bank_id=BANK_ID,
        content=content,
        context="Amazon Fine Food customer review"
    )

    print("SUCCESS: Customer review retained!")

    # RECALL: Retrieve related memory
    result = client.recall(
        bank_id=BANK_ID,
        query="What customer feedback was stored?"
    )

    print("\nRETRIEVED MEMORIES:")

    for memory in result.results:
        print(memory.text)

    # REFLECT: Generate an insight
    answer = client.reflect(
        bank_id=BANK_ID,
        query=(
            "Summarize the customer feedback "
            "and explain what it tells us about "
            "the product."
        )
    )

    print("\nAI MEMORY INSIGHT:")
    print(answer.text)

except Exception as e:
    print("ERROR:", e)

finally:
    client.close()
