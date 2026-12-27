
from datasets import load_dataset

print("Downloading PhiUSIIL dataset...")

dataset = load_dataset(
    "it4lia/PhiUSIIL_cleaned"
)

print(dataset)

# Save training data as CSV
for split_name, split_data in dataset.items():
    output_path = f"backend/datasets/phiusiil_{split_name}.csv"
    split_data.to_csv(output_path)
    print(f"Saved: {output_path}")

print("Dataset download completed!")
