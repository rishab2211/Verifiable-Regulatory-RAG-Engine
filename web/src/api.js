// Talks to the FastAPI backend. In development Vite proxies /query and /pdf to port 8000.

export class AskError extends Error {}

const MESSAGES = {
  422: "Type a question between 3 and 500 characters.",
  503: "The language model is not responding. Try again in a minute.",
};

// Returns { answer, seconds }: the checked answer and how long the round trip took.
export async function askQuestion(question, signal) {
  const started = performance.now();
  let response;
  try {
    response = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new AskError("Can't reach the server. Check that the API is running on port 8000.");
  }
  if (!response.ok) {
    throw new AskError(MESSAGES[response.status] ?? "The answer could not be produced. Try again.");
  }
  const answer = await response.json();
  return { answer, seconds: (performance.now() - started) / 1000 };
}

export function pdfLink(documentId, page) {
  return `/pdf/${encodeURIComponent(documentId)}#page=${page}`;
}
