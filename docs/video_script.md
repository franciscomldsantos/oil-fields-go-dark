# Video script - "Did the oil fields go dark?" (about 15 minutes)

Split as the shipping guidelines suggest: question 2 min, data 2 min, method 4 min, results 5 min, next steps 2 min.
About 130 words a minute; adapt the wording so it sounds like you. Figures are in `figures/` (PNG copies for slides).

## Slide outline

| # | Slide | Content | Time |
|---|---|---|---|
| 1 | Title | Title, your name, course, date | 0:00 |
| 2 | Why | Official oil data are late and missing; the 2026 Gulf shut-ins; flares are visible from space | 0:20 |
| 3 | The question | The question in one sentence; what an answer looks like; the naive benchmark | 1:15 |
| 4 | Data sources | EOG flare sites, FIRMS VIIRS (two satellites), JODI, EIA; licences | 2:00 |
| 5 | Where the heat comes from | `fig1_sites_boxes.png` | 2:45 |
| 6 | Which nights were observed | Observation area, main pass, the Kuwait/Saudi check | 3:15 |
| 7 | The target and the signals | Change in log output vs. change in heat; four signals; seasonal adjustment (`fig2_seasonal_profile.png`) | 4:00 |
| 8 | Three methods, one job each | Regression / forest + network / Gaussian process | 5:15 |
| 9 | How the models are judged | Train 2012-2024, test 2025-2026 once; MAE; loss-gain test; time-ordered validation | 7:00 |
| 10 | Heat and output over time | `fig3_heat_output_countries.png` | 8:00 |
| 11 | Regression result | Table 2 numbers; `fig4_country_slopes.png` | 8:45 |
| 12 | Forecasts | `fig5_forecast_errors.png` | 10:00 |
| 13 | Did heat reveal the shut-ins? | `fig6_gulf_2026_gp.png`, then `fig7_gulf_2026_eia.png` | 11:00 |
| 14 | Robustness | Table 6 in one line per check | 12:30 |
| 15 | What I would do next | Limits and next steps | 13:00 |
| 16 | Summary | Three sentences | 14:30 |

## Script

### 1. The question (0:00-2:00)

**[Slide 1]** Hello, my name is Francisco Manuel Lameiras dos Santos, and this is my project for Advanced Data
Analytics at HEC Lausanne: "Did the oil fields go dark?"

**[Slide 2]** Official oil statistics are slow. The JODI database, the main public source of monthly crude production
by country, comes out two to three months late, and several big producers simply stop reporting: Iran since 2018,
the Emirates since 2019, Russia since 2023, Iraq since 2024. In March 2026, during the war between Iran and the
United States and Israel, the Strait of Hormuz was effectively closed and crude output collapsed across the Gulf -
Kuwait's halved, Saudi Arabia's fell by a third - and most Gulf producers had no official figures at all.

But oil comes out of the ground with gas, and where that gas cannot be used it is burned in flares. Flares are among
the hottest things on Earth at night, and the VIIRS sensors on two satellites see them every night. So the idea is
simple: if flaring rises and falls with production, flare heat could tell us what the official figures cannot.

**[Slide 3]** My question is: does satellite-observed night-time heat from gas flares predict a country's monthly crude
oil output, and did it reveal the 2026 Gulf shut-ins? I measure "predict" against a hard, honest benchmark: the naive
forecast that output stays at its last reported value. If heat cannot beat that, heat is not useful - and that would be
the finding.

### 2. The data (2:00-4:00)

**[Slide 4]** Four sources. The Earth Observation Group publishes yearly catalogues of flare sites; I linked the
catalogues of 2012 to 2024 into one list of 41,000 sites. NASA's FIRMS service gives every hot pixel the VIIRS sensors
detect, with its fire radiative power in megawatts. I downloaded 92 million rows from two satellites, Suomi-NPP and
NOAA-20, and I keep them as separate series. Official production comes from JODI, and the U.S. Energy Information
Administration gives a second production source and official U.S. state data.

**[Slide 5]** Each night detection is matched to its nearest flare site in the whole world catalogue, within 2 km, so a
Qatari flare is never counted as Saudi. That leaves 11 million detections at 26,587 oil-field flares in 15 countries.

**[Slide 6]** The hardest cleaning problem was this: if no heat is seen at Kuwait's flares on a night, were the flares
out, or did the satellite not see Kuwait? FIRMS publishes a list of missing days, but it is wrong - it lists all of May
2026 as missing, although the data are there. So I decide it from the data: a night counts as observed if the
satellite recorded anything at all in a region around the country's flares on that night's pass. The region is wider
than the flares on purpose, so that a night when the flares really went dark still counts - as a zero. This matched an
earlier test exactly for Saudi Arabia, and for Kuwait on 570 of 577 nights; the other seven were cloudy.

### 3. The method (4:00-8:00)

**[Slide 7]** For each country and month I compare the change in output since the last reported month with the change
in heat over the same months. Working in changes removes the huge differences between countries - Iraq's flares give
off 36 times more heat per barrel than Saudi Arabia's - and it means that "does heat beat the naive forecast" and
"within a country, does more heat mean more oil" become the same test.

Heat enters as four signals: heat per observed night, detections per night, the number of flaring sites, and the
share of nights with a detection. One surprise: heat has a strong calendar cycle. Nigeria's flares look five times
hotter in January than in August - most likely the clouds of the rainy season, not the oil. So I remove each country's average
calendar pattern, estimated on the training years only.

**[Slide 8]** I use three methods, and each has one job.

First, a regression with country fixed effects. Its job is to give the main answer. I fit four models: no change, a
country trend, heat only, and trend plus heat, so that I can see what heat adds. Standard errors are clustered by
country - with only 15 countries, so I read borderline p-values carefully.

Second, a random forest and a small neural network. Their job is to check whether the answer depends on assuming a
straight line. Maybe only big heat changes matter, or the link differs by country. They get exactly the same inputs.

Third, a Gaussian process. Its job is uncertainty. To say whether the 2026 falls were "visible", I need to know how
far reported output was from what heat implied, compared with normal noise. The Gaussian process gives every forecast
a 95% interval. I fit one per country, and its starting point is the naive forecast.

**[Slide 9]** Everything is trained on 2012 to 2024 and tested once on 2025 and 2026. The settings of the forest, the
network and the Gaussian process are chosen by validation in time order inside the training years, never on the test
years. I compare forecasts by their mean absolute error, and I test whether a model beats the naive forecast by more
than chance.

### 4. The results (8:00-13:00)

**[Slide 10]** First, a look at the data. In Iraq, heat and output rise together. In Saudi Arabia and the United
States, heat jumps around while output barely moves. That already hints at the answer.

**[Slide 11]** The regression: none of the four heat signals is significant, jointly or alone - the joint p-value is
0.37 - and heat adds one percentage point of R-squared. A 10% rise in heat goes with a 0.04% change in output. Two
of the signals, heat and the number of detections, move almost together - their changes correlate 0.83 - so I read
the joint test, not the single coefficients. So pooled across countries: no link.

But the per-country slopes tell a story. Heat follows output clearly in Iraq, Nigeria and Oman, and probably Libya. In
Saudi Arabia, Kuwait, the Emirates and the United States, nothing. And the six countries that flare least per barrel
all show nothing. Flare heat measures gas that is not used - so it can only follow output where flaring is the normal
way of getting rid of the gas.

**[Slide 12]** Out of sample, on 2025 and 2026: the naive forecast has a mean absolute error of 5.0%. Heat only: 5.05%.
The forest: 5.14%. The network: 5.19%. No model beats doing nothing. The forest and network were also no better in
validation, and the one pattern the forest found rested on three Libyan months of 2013.

**[Slide 13]** Now the Gulf. In March 2026 Kuwait's output fell by 53% and Saudi Arabia's by 36%. Both falls are far
outside the heat-based intervals. Heat did fall that month, by about 29% in both countries, but that is a normal month
for them. The big heat moves came at the wrong time: Kuwait's heat collapsed in May, a month late, and jumped six-fold
in June when output came back. Saudi heat almost tripled in April while output was still 42% down.

With EIA's figures I can add Iraq, which stopped reporting to JODI: there the shut-in is unmistakable. Heat fell 68%
in one month, 6.6 standard deviations below normal, together with output. And in the Emirates heat went up 23 times
while output fell - perhaps gas that could no longer be processed was flared, or fires from the strikes on Gulf
energy sites; the satellite data cannot tell a flare from a fire.

**[Slide 14]** The forecasting conclusion survives four checks: EIA instead of JODI, the NOAA-20 satellite instead of
Suomi-NPP, no seasonal adjustment, and official U.S. state data, where only North Dakota - the high-flaring state -
shows a link. One caveat: on 2018 to 2024 alone, the heat signals are jointly significant - but as a contrast
between heat and detection counts, not "more heat, more oil", and it still does not forecast.

### 5. What I would do next (13:00-15:00)

**[Slide 15]** The limits. My benchmark uses the last reported month, but in real time JODI is two to three months
late, so a real nowcast would face an easier benchmark. Monthly averages hide when within the month something
happened. Heat is not gas volume, and the satellite cannot tell a flare from a fire at the same site. And with 15
countries, inference is fragile.

Next, I would build country-specific models for the high-flaring producers like Iraq, where heat works; use weekly
instead of monthly heat to catch the timing of shut-ins; and switch to NOAA-20 and NOAA-21, because Suomi-NPP stopped
on 2 November 2026.

**[Slide 16]** To sum up: flare heat does not predict monthly oil output in general. It works only where a lot of gas
is flared, which is why Iraq's 2026 shut-in was visible from space and Kuwait's and Saudi Arabia's were not. Thank you.
