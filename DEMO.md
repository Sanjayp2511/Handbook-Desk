# Handbook Desk: 60-second demo

Start with the fictional handbook selected. Record the browser, and zoom out if needed to show the question and citation together.

| Time | On screen | Say |
| --- | --- | --- |
| 0–10s | Show the title and the PDF card. | “Say a parent wants to check when term fees are due. Instead of searching a whole handbook, they can ask Handbook Desk.” |
| 10–24s | Click **When are term fees due?** Show the answer, then click **Open page 3**. | “It finds the deadline and shows the exact passage. I can open page three to verify it.” |
| 24–35s | Go back, click **How do I request planned leave?**, then ask **What's today's lunch menu?** | “It can also find the leave process. The handbook has no lunch menu, so here it says there isn't enough evidence.” |
| 35–49s | Show the README evaluation table. | “This uses FastAPI and BM25-style keyword retrieval. On 17 hand-written questions, it got the right passage and page on all 12 answerable ones, and declined four of five unsupported ones.” |
| 49–60s | Return to the source panel. | “It did miss a question about a late fee. I'd test on more handbooks and measure how long people take to verify an answer.” |

## Interview follow-ups

- **How are citations assigned?** Each indexed passage keeps its original PDF page number. The result links to that page and shows the exact extracted text. Viewers that ignore the page link still show the document, and the page number is visible in the answer.
- **What makes it run without an API key?** Default answers are retrieved excerpts. Optional local generation can summarize them, but it may misread the source. The project checks whether the cited pages were retrieved, not whether every claim is true.
- **What would you change for a release?** Add a held-out set from varied handbooks, test hybrid retrieval on paraphrases, and measure unsupported-answer rate. Limit a recruiter demo to the sample PDF. Don't use sensitive documents in this prototype.

Run the demo yourself before recording and describe the design choices you can explain. The handbook is fictional, and this is a locally tested prototype, not a deployed school service.
