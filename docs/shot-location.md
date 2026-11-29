# Shot location and geometry

`src/shot_location.py` derives reusable location zones from OpenPlay's 0–100
coordinate system, where teams attack toward `x = 100`. It classifies shots as
inside the six-yard box, penalty box, or outside the box, with a centre/right/
left lane. It independently recalculates distance to the goal centre and
visible angle to the goalposts, retaining the provider values for comparison.

The generated output is `data/derived/shot_location.parquet`. The nine-season
United shot data validates against the provider geometry using 0.01 m distance
and 0.001 radian angle tolerances.
