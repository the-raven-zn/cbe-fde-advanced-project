# Model switch rule
A cheaper model may replace the large model for a task only if ALL are true:
1. Its overall accuracy is within 3 points of the large model.
2. No language slice with 4 or more cases scores under 70%.
3. The task is not safety-related (incident severity stays on the large model).
