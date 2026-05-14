from src.agent import StockAnalysisAgent


def main():
    agent = StockAnalysisAgent()

    print("Stock Analysis Agent")
    print("Example: Analyze Tesla stock for the last 30 days")
    print("Type 'exit' to stop.\n")

    while True:
        user_prompt = input("Enter request: ").strip()

        if user_prompt.lower() in {"exit", "quit"}:
            break

        if not user_prompt:
            continue

        answer = agent.run(user_prompt)
        print("\nAgent answer:\n")
        print(answer)
        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    main()
