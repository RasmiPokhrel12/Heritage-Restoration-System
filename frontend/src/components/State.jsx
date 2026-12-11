export const Loading = ({ label = 'Loading' }) => (
  <div className="state" role="status"><span className="spinner" aria-hidden="true" />{label}…</div>
);

export const ErrorBox = ({ error, onRetry }) => (
  <div className="state state--error" role="alert">
    <p>{error?.message || 'Something went wrong.'}</p>
    {onRetry && <button className="btn btn--ghost" onClick={onRetry}>Try again</button>}
  </div>
);

export const Empty = ({ children }) => <div className="state">{children}</div>;
