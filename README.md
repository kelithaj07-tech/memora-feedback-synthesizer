

\# Memora – AI-Powered User Feedback Synthesizer



Memora is an AI-powered application that analyses customer feedback and uses Hindsight long-term agent memory to identify recurring complaints and generate product improvement insights.



\## Features



\- Customer review dataset processing

\- Sentiment classification using ratings

\- Keyword-based topic identification

\- Historical feedback analytics

\- SQLite data storage

\- Hindsight Retain, Recall and Reflect

\- AI-generated product recommendations

\- Interactive Streamlit dashboard



\## Technology Stack



\- Python

\- Streamlit

\- Pandas

\- SQLite

\- Hindsight

\- Plotly



\## Dataset



Amazon Fine Food Reviews:



https://www.kaggle.com/datasets/snap/amazon-fine-food-reviews



The application uses a sample of up to 500 reviews.



\## Installation



1\. Clone the repository.

2\. Create a Python virtual environment.

3\. Install requirements.

4\. Configure Hindsight credentials.

5\. Prepare the dataset.

6\. Run the application.



```bash

py -3.13 -m venv venv

venv\\Scripts\\activate

pip install -r requirements.txt

python prepare\_data.py

streamlit run app.py

```



\## Environment Configuration



Create a `.env` file:



```env

HINDSIGHT\_API\_KEY=YOUR\_API\_KEY

HINDSIGHT\_BASE\_URL=https://api.hindsight.ai

```



Never publish API credentials.



\## Hindsight Memory



Memora uses three core operations:



\- Retain: Store customer feedback.

\- Recall: Retrieve relevant historical memories.

\- Reflect: Generate contextual insights.



Memory Bank: `memora-feedback`



\## Project Structure



```text

memora/

├── app.py

├── prepare\_data.py

├── test\_hindsight.py

├── requirements.txt

├── README.md

├── .gitignore

├── dataset/

└── data/

```



\## Future Enhancements



\- Advanced NLP sentiment classification

\- Automatic topic clustering

\- Real-time feedback integration

\- Multi-product analytics

\- Evidence-based recommendations



\## Project Tagline



Memora doesn't just analyse customer feedback. It remembers, learns and helps businesses improve.



