import { useRef, useState } from "react";
import { AskError, askQuestion } from "./api.js";
import AnswerView from "./AnswerView.jsx";

const EXAMPLES = [
  "What does paragraph 36D require?",
  "Can an NBFC lend against its own shares?",
  "What is the current RBI repo rate?",
];

export default function App() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null); // { answer, seconds } or null
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(null);

  async function ask(text) {
    const trimmed = text.trim();
    if (trimmed.length < 3) {
      setError("Type a question between 3 and 500 characters.");
      return;
    }
    inFlight.current?.abort(); // a newer question replaces any unfinished one
    const controller = new AbortController();
    inFlight.current = controller;

    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await askQuestion(trimmed, controller.signal));
    } catch (e) {
      if (e.name === "AbortError") return;
      setError(e instanceof AskError ? e.message : "The answer could not be produced. Try again.");
    } finally {
      if (inFlight.current === controller) {
        inFlight.current = null;
        setBusy(false);
      }
    }
  }

  function tryExample(text) {
    setQuestion(text);
    ask(text);
  }

  return (
    <main>
      <header>
        <h1>Ask the NBFC Directions</h1>
        <p className="intro">
          Answers come only from three RBI Master Directions for NBFCs. Each quote is checked
          against the page it came from, and you are told when the documents don't say.
        </p>
      </header>

      <form
        className="ask-form"
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <label htmlFor="question" className="visually-hidden">Your question</label>
        <input
          id="question"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          maxLength={500}
          autoComplete="off"
          placeholder="What provision is needed for a loan doubtful for two years?"
        />
        <button className="ask" type="submit" disabled={busy}>
          {busy ? "Checking…" : "Ask"}
        </button>
      </form>

      <p className="examples">
        <span>Try</span>
        {EXAMPLES.map((text) => (
          <button key={text} type="button" onClick={() => tryExample(text)} disabled={busy}>
            {text}
          </button>
        ))}
      </p>

      <p className="status" role="status" aria-live="polite">
        {busy ? "Searching the documents and checking every quote…" : error}
      </p>

      {result && <AnswerView answer={result.answer} seconds={result.seconds} />}

      <footer>
        For research only. Check the cited page in the official document before relying on it.
        Not legal advice. Not affiliated with the Reserve Bank of India.
      </footer>
    </main>
  );
}
