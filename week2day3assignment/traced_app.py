from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()  # reads .env into environment variables

llm = ChatOpenAI(model="gpt-4o-mini")

prompts = [
    "What is the capital of Japan? Answer in one word.",
    "Explain what an API is in two simple sentences.",
    "Write a 300-word beginner guide on why tracing helps debug LLM apps.",
]

for i, p in enumerate(prompts, start=1):
    answer = llm.invoke(p).content
    print(f"--- Prompt {i}: {p}")
    print(answer, "\n")