from pathlib import Path

import pandas as pd

DATA_PATH = Path("data/raw/fraudTrain.csv")
OUTPUT_PATH = Path("data/processed")


def prepare_data() -> None:
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_PATH)

    # Create accounts without exposing card numbers.
    accounts = df[["cc_num"]].drop_duplicates().reset_index(drop=True)
    accounts["id"] = accounts.index + 1
    accounts["account_number"] = [f"ACC-{i:06d}" for i in accounts["id"]]
    accounts["account_type"] = "credit"
    accounts["currency"] = "USD"

    # Create merchants.
    merchants = df[["merchant"]].drop_duplicates().reset_index(drop=True)
    merchants["id"] = merchants.index + 1
    merchants["name"] = merchants["merchant"].str.replace("fraud_", "", regex=False)
    merchants["category"] = "Unknown"
    merchants["country"] = "USA"

    # Create categories.
    categories = df[["category"]].drop_duplicates().reset_index(drop=True)
    categories["id"] = categories.index + 1
    categories["name"] = categories["category"]

    # Create transactions.
    transactions = pd.DataFrame(
        {
            "account_id": df["cc_num"].map(accounts.set_index("cc_num")["id"]),
            "merchant_id": df["merchant"].map(merchants.set_index("merchant")["id"]),
            "category_id": df["category"].map(categories.set_index("category")["id"]),
            "amount": df["amt"],
            "transaction_date": pd.to_datetime(df["trans_date_trans_time"]),
            "status": df["is_fraud"].map({0: "legitimate", 1: "fraud"}),
        }
    )

    accounts[["id", "account_number", "account_type", "currency"]].to_csv(
        OUTPUT_PATH / "accounts.csv", index=False
    )

    merchants[["id", "name", "category", "country"]].to_csv(
        OUTPUT_PATH / "merchants.csv", index=False
    )

    categories[["id", "name"]].to_csv(OUTPUT_PATH / "categories.csv", index=False)

    transactions.to_csv(
        OUTPUT_PATH / "transactions.csv",
        index=False,
    )

    print("Data preparation completed!")
    print("Accounts:", len(accounts))
    print("Merchants:", len(merchants))
    print("Categories:", len(categories))
    print("Transactions:", len(transactions))


if __name__ == "__main__":
    prepare_data()
