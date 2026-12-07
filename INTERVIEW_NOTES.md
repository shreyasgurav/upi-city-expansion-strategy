# Interview notes

Questions I expect about this project, with short answers I can say out loud. Numbers are from `data/processed/` and match the memo.

## The project in 30 seconds

"I took the role of an analyst at a made-up Mumbai soundbox startup that has to pick 3 new cities. I used PhonePe Pulse district data, Census and Economic Census counts to score 10 cities, sized each market, and built unit economics and a 24-month P&L in Python and in Excel with live formulas. The answer is Surat, Ahmedabad and Hyderabad, launched one after another. The more important finding is that the unit economics are thin, an LTV/CAC of 1.5x, so I recommended Surat only as a 90-day test with four kill criteria."

## Questions and answers

**1. Why these 10 candidate cities?**
Cities a Mumbai field team can reach, with a mix of big metros, Gujarat, large state capitals and mid-size trading cities. I left out Delhi NCR and Kolkata on purpose (far, crowded), and Thane and Navi Mumbai (part of Mumbai). The list is a config, so it is one edit to test others.

**2. Why not rank cities by PhonePe transactions?**
Because that mostly ranks PhonePe's market share. Bengaluru and Hyderabad have about 10 times Surat's PhonePe transactions but less than twice its urban population. So size is half Census urban population and half PhonePe merchant count, and growth gets its own pillar because a steady market share cancels out in a growth rate.

**3. How did you choose the weights?**
They are a judgement: size 30, growth 25, and 15 each for engagement, competition and ease of operations. I did not want the answer to rest on that, so I reran it with six weight sets. Hyderabad stays in the top three in all six, and Surat and Ahmedabad in five of six.

**4. Nashik ranked third. Why is it not picked?**
Its SOM is about 2,611 shops, and a city team needs about 2,640 active shops just to cover its monthly fixed cost. So it can never pay for itself in the Base case. The rule is the top three cities that pass the P&L test, so Ahmedabad comes in.

**5. How is "competition" measured?**
PhonePe merchants per 1,000 people. More merchants per person means more shops already have a QR, and probably a soundbox from PhonePe or Paytm. Lower is better. It is a proxy, not a count of soundboxes, because no public data gives that.

**6. Walk me through TAM, SAM and SOM for Surat.**
Urban population 48.5 lakh x 48.3 establishments per 1,000 people x 35.41% retail, grown at 3% a year for 13 years, gives about 1.22 lakh shops (TAM). 80% fit a soundbox: about 97,000 (SAM). We win 5% in two years: about 4,900 shops (SOM).

**7. PhonePe shows 4 lakh merchants in Surat but your TAM is 1.2 lakh. Isn't that wrong?**
The cross-check flags exactly that, so it is in the methodology. Pulse counts every merchant ever registered, including hawkers, service providers and inactive accounts. TAM counts fixed retail shops from the 2013 census. So TAM is a floor. I kept it because a soundbox needs a fixed counter, and most extra Pulse merchants already have PhonePe, so they are competition, not open market.

**8. How do you make money if small merchants pay zero MDR?**
That is why the model has no payment-fee revenue. I checked the DFS FAQ: from 15 October 2026 there is 0.4% MDR on payments above ₹2,000, but only for larger merchants; shops under ₹1 lakh a month stay at zero. So revenue is rental (₹99), app subscriptions (15% take-up at ₹149) and a 2% referral fee on loans.

**9. Explain the payback formula.**
A shop earns ₹95 a month but each month 2.5% of shops leave. So the expected cash after n months is a falling series: 95 x (1 - 0.975^n) / 0.025. Setting that equal to the ₹1,501 up-front cost and solving for n gives about 20 months. Without churn it would be 15.9 months.

**10. Why cap LTV at 36 months?**
A seed-stage company should not count on value beyond three years from a device a shop can return any month. It also keeps LTV from looking big just because churn is low.

**11. LTV/CAC is 1.5x. Why recommend expanding at all?**
I do not, fully. I recommend one city as a test. Each city covers its running costs by month 6 or 7, so the business works at the operating level; it is the up-front device and sales spend that does not come back fast enough. The biggest levers are price and churn, and both can be measured cheaply in one city. If they fail the kill criteria, we stop with about ₹87 lakh spent rather than ₹3.3 crore.

**12. Does the Bear case change your city choice?**
Not the ranking, because the scores come from market data. It changes whether to expand: in the Bear case no city covers its running costs. In the Bull case, Nashik becomes viable and would replace Ahmedabad.

**13. What was the most important input?**
Rental price. Moving it from ₹79 to ₹119 moves LTV/CAC from 1.19x to 1.83x. Then churn, app take-up, sales cost and device cost. That is why the Surat plan includes a ₹99 vs ₹119 price test.

**14. Why Holt-Winters? Did it work?**
Quarterly data with a trend and a seasonal pattern is the textbook case. I fit it on log values with a damped trend, held out the last 4 quarters, and compared it with naive and seasonal naive. It won in 10 of 11 series (India: 3.7% MAPE vs 11.8% naive) and lost in Jaipur, where growth slowed sharply. I report that rather than hide it. The forecast is context only; it does not drive the P&L.

**15. How did you check the data?**
Districts add up to Pulse's own state totals with a 0.000000% gap. I flagged 103 odd rows (lockdown drops, life-to-date counts that fell, new districts) and checked which ones touch my cities: none fall inside the windows I used. I matched 734 of 735 map shapes to Pulse districts.

**16. How do you know the Excel model is right?**
It is built by a script with real formulas, recalculated in LibreOffice, and a pytest file compares the Excel results with the Python model: unit economics, all three scenarios, sizing, P&L, scorecard and picks. The workbook also has a Checks sheet that shows ALL PASS.

**17. What would you do with more time or data?**
Get real churn and sales cost from Mumbai and Pune cohorts, which would replace my two most important assumptions. Get soundbox market share by city if a vendor or NPCI report has it. And redo shop counts when the 7th Economic Census is published.

**18. What would make you change the recommendation?**
If Surat churn runs above 3.5% a month for two months, sales cost goes above ₹950, fewer than 600 shops are active by day 90, or app take-up stays under 10%. Any one of those stops the next city.

**19. What is the biggest weakness of this analysis?**
It is built on PhonePe data and my own cost estimates. Pulse is about 45% of UPI, and its share varies by state. The cost inputs are reasoned estimates, not quotes. I have tried to make both visible: every assumption has a confidence level, and the plan is designed to replace the weak ones with real numbers within 90 days.

**20. Why is Hyderabad last if it ranks first?**
It is the most crowded of the three picks (151 PhonePe merchants per 1,000 people, against 66 in Surat), it costs more to run, and its city spreads over three districts. It is better to prove the playbook in Surat and Ahmedabad first.

## Guesstimates

Structure for each: say the approach, state the assumptions, do the maths out loud, sanity-check.

**G1. How many kirana and small retail shops are there in Surat?**
48.5 lakh urban people. About 48 establishments per 1,000 people (Economic Census) gives about 2.3 lakh. About 35% are retail: about 82,000 in 2013. Grow 3% a year for 13 years (x1.47): about 1.2 lakh. Sanity check: about 1 shop per 40 people in a city, which feels right.

**G2. How many soundboxes are in use in India?**
Start from data: Pulse shows about 5.2 crore registered PhonePe merchants in 2026 Q3 (life to date, so many are inactive). Assume half are still active: 2.6 crore. Assume 40% of those are fixed shops with enough daily payments to want audio alerts: about 1 crore. Assume 60% of those already have a soundbox from someone: about 60 lakh. Every step after the first is an assumption, so give a range (40 lakh to 1 crore) and say how to check it: Paytm's and PhonePe's own device disclosures.

**G3. What monthly revenue could one city bring in after two years?**
SOM about 5,000 shops x ₹125 a month = about ₹6 lakh a month, or about ₹75 lakh a year. That matches the model (Surat month 24: about ₹6.3 lakh a month). The point: a soundbox city business is small, so cost control matters.

**G4. How many shops can one field rep sign in a month?**
8 hours a day, about 30 minutes per visit including travel: 16 visits. 1 in 6 converts: 2 to 3 shops a day. 24 working days: about 60 a month. That is the model's Base value.

**G5. How many UPI payments happen in Surat in a day?**
PhonePe did about 82.5 crore transactions in Surat over the last 4 quarters. 82.5 crore / 365 = about 22.6 lakh a day on PhonePe. PhonePe is about 45% of UPI, so all UPI is about 50 lakh a day, if its share in Surat matches the national share. Check: about 48 lakh urban people making about one UPI payment a day each. Plausible.
