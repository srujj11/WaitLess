export function Card({ children, className = "", ...rest }) {
  return (
    <section className={`ui-card ${className}`.trim()} {...rest}>
      {children}
    </section>
  );
}
