df = pd.DataFrame({
    "norm": np.random.normal(size=100)
})
result = pg.normality(df['norm'])

#sns.histplot(df['norm'], kde=True)

pg.qqplot(df['norm'])
