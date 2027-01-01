type Option<T> = { value: T; label: string };

export function Choice<T extends string | number>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: Option<T>[];
  value: T;
  onChange?: (value: T) => void;
}) {
  return (
    <div aria-label={label} className="choice" role="group">
      {options.map((option) => (
        <button
          aria-pressed={option.value === value}
          key={option.value}
          onClick={() => onChange?.(option.value)}
          type="button"
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
