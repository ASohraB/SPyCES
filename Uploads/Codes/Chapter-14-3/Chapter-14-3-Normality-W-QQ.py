df = pd.DataFrame({
    "studyTime": [0.67, 1.00, 1.67, 2.00, 2.00, 1.67, 3.33, 4.00],
    "grade": [177, 100, 184, 180, 190, 207, 168, 393],
        "priorClass": [1, 0, 1, 0, 1, 0, 1, 0],

})


result = pg.normality(df['studyTime']())
sns.histplot(df['studyTime'], kde=True)

pg.qqplot(df['studyTime'])
