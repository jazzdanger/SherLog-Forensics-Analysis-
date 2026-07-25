import pandas as pd

df = pd.read_csv('data/processed/cybercrime_forensic_dataset_clean.csv', parse_dates=['Timestamp'])
df['Label_Binary'] = (df['Label'] == 'Suspicious').astype(int)
df['Is_Off_Hours'] = df['Hour'].apply(lambda h: 1 if (h >= 22 or h < 6) else 0)
df['Is_Failed'] = (df['Action'] == 'Failed').astype(int)
df['Is_High_Login'] = (df['Login_Attempts'] >= 7).astype(int)
SENSITIVE = ('secret', 'confidential', 'password', 'backup')
df['Is_Sensitive'] = df['Resource_Accessed'].str.lower().str.contains('|'.join(SENSITIVE)).astype(int)
HIGH_RISK = {'USB_Insert', 'Remote_Login', 'File_Deletion'}
df['Is_High_Risk_Activity'] = df['Activity_Type'].isin(HIGH_RISK).astype(int)

features = ['Is_Off_Hours', 'Is_Failed', 'Is_High_Login', 'Is_Sensitive', 'Is_High_Risk_Activity', 'Login_Attempts', 'File_Size', 'Hour']
print('Pearson correlations with Label_Binary:')
for f in features:
    print(f'  {f}: {df[f].corr(df["Label_Binary"]):.4f}')

print()
print('Suspicious events by Activity_Type:')
print(df.groupby('Activity_Type')['Label_Binary'].mean().sort_values(ascending=False))
print()
print('Suspicious events by Action:')
print(df.groupby('Action')['Label_Binary'].mean().sort_values(ascending=False))
print()
print('Avg Login_Attempts - Normal vs Suspicious:')
print(df.groupby('Label')['Login_Attempts'].mean())
print()
print('Off-hours rate - Normal vs Suspicious:')
print(df.groupby('Label')['Is_Off_Hours'].mean())
