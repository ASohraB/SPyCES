df = pd.DataFrame({
    "unif": np.random.uniform(size=100)
})
result = pg.normality(df['unif'])

#sns.histplot(df['unif'], kde=True)

pg.qqplot(df['unif'])