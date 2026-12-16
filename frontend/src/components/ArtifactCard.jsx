export default function ArtifactCard({ artifact, compact = false }) {
  const rows = [
    ['Period', artifact.historical_period],
    ['Location', artifact.location],
    ['Architectural style', artifact.architectural_style],
  ].filter(([, v]) => v);
  return (
    <article className="artifact">
      <h3>{artifact.name}</h3>
      {artifact.category && <p className="muted">{artifact.category}</p>}
      {rows.length > 0 && (
        <dl className="facts">
          {rows.map(([k, v]) => (<div key={k}><dt>{k}</dt><dd>{v}</dd></div>))}
        </dl>
      )}
      {artifact.cultural_significance && <p><strong>Why it matters. </strong>{artifact.cultural_significance}</p>}
      {!compact && artifact.historical_background && <p><strong>Background. </strong>{artifact.historical_background}</p>}
    </article>
  );
}
