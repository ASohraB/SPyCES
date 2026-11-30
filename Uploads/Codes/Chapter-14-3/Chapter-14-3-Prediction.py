nhanes = pd.read_csv(
    "https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv"
)

children = nhanes[nhanes["AgeInYearsAtScreening"] < 18]

# Randomly select 96 children
samp = children.sample(n=96, random_state=12345)

# Split into train and test
train = samp.iloc[:48].copy()
test = samp.iloc[48:].copy()

model = smf.ols('WeightKg ~ AgeInYearsAtScreening + StandingHeightCm',data=train).fit()

rmse_train = np.sqrt(np.mean((train["WeightKg"] -  model.predict(train)) ** 2))
rmse_test = np.sqrt(np.mean((test["WeightKg"] -  model.predict(test)) ** 2))
