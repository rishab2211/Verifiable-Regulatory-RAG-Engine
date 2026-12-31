import { pdfLink } from "./api.js";

// One answer: the text, a warning when sources disagree, and every quote with its proof.
export default function AnswerView({ answer, seconds }) {
  if (answer.status === "not_found") {
    return (
      <section className="result" aria-labelledby="result-heading">
        <h2 id="result-heading" className="visually-hidden">Answer</h2>
        <p className="not-found">Not found in these documents.</p>
        <p className="hint">
          Nothing in the three Directions answers this closely enough. Try naming the rule,
          paragraph or type of loan you mean.
        </p>
      </section>
    );
  }

  const count = answer.citations.length;
  return (
    <section className="result" aria-labelledby="result-heading">
      <h2 id="result-heading" className="visually-hidden">Answer</h2>
      <p className="answer">{answer.answer}</p>

      {answer.sources_disagree && (
        <p className="disagree" role="note">
          These sources give different values for the same rule. Compare the pages below
          before relying on either.
        </p>
      )}

      <h3 className="evidence-heading">
        {count === 1 ? "1 quote, found word for word" : `${count} quotes, each found word for word`}
        {" "}<span className="timing">in {seconds.toFixed(1)} s</span>
      </h3>
      <ol className="evidence">
        {answer.citations.map((c) => (
          <li key={`${c.document_id}-${c.page}-${c.quote}`}>
            <blockquote>{c.quote}</blockquote>
            <p className="source">
              <span className="check" aria-hidden="true">✓</span>
              Page {c.page}, {c.title}.{" "}
              <a href={pdfLink(c.document_id, c.page)} target="_blank" rel="noopener">
                Open page {c.page}
              </a>
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
