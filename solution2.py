import pandas as pd
import numpy as np

# Create the dataset from the previous turn
data = {
    'Day': ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10'],
    'Outlook': ['Sunny', 'Sunny', 'Overcast', 'Rain', 'Rain', 'Rain', 'Overcast', 'Sunny', 'Sunny', 'Rain'],
    'Humidity': ['High', 'High', 'High', 'High', 'Normal', 'Normal', 'Normal', 'High', 'Normal', 'Normal'],
    'Wind': ['Weak', 'Strong', 'Weak', 'Weak', 'Weak', 'Strong', 'Strong', 'Weak', 'Weak', 'Weak'],
    'Play': ['No', 'No', 'Yes', 'Yes', 'Yes', 'No', 'Yes', 'No', 'Yes', 'Yes']
}
df = pd.DataFrame(data)

def entropy(target_col):
    elements, counts = np.unique(target_col, return_counts=True)
    entropy = np.sum([(-counts[i]/np.sum(counts)) * np.log2(counts[i]/np.sum(counts)) for i in range(len(elements))])
    return entropy

def info_gain(data, split_attribute_name, target_name="Play"):
    total_entropy = entropy(data[target_name])
    vals, counts= np.unique(data[split_attribute_name], return_counts=True)
    weighted_entropy = np.sum([(counts[i]/np.sum(counts)) * entropy(data.where(data[split_attribute_name]==vals[i]).dropna()[target_name]) for i in range(len(vals))])
    return total_entropy - weighted_entropy

# Root split is Outlook
# Branch Sunny:
sunny_df = df[df['Outlook'] == 'Sunny']
# Check IG for Humidity vs Wind on Sunny branch
ig_humidity_sunny = info_gain(sunny_df, 'Humidity')
ig_wind_sunny = info_gain(sunny_df, 'Wind')

# Branch Rain:
rain_df = df[df['Outlook'] == 'Rain']
# Check IG for Humidity vs Wind on Rain branch
ig_humidity_rain = info_gain(rain_df, 'Humidity')
ig_wind_rain = info_gain(rain_df, 'Wind')

print(f"Sunny branch: Humidity Gain={ig_humidity_sunny:.3f}, Wind Gain={ig_wind_sunny:.3f}")
print(f"Rain branch: Humidity Gain={ig_humidity_rain:.3f}, Wind Gain={ig_wind_rain:.3f}")
