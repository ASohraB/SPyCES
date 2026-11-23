df = pd.DataFrame({
    "studyTime": [0.67, 1.00, 1.67, 2.00, 2.00, 1.67, 3.33, 4.00],
    "grade": [177, 85, 184, 80, 190, 77, 168, 93],
        "priorClass": [1, 0, 1, 0, 1, 0, 1, 0],

})

sl.code(smf.ols("grade ~ studyTime * priorClass", data=df).fit().summary())