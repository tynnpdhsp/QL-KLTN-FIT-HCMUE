import { createContext, type ReactNode, useContext, useId } from "react";

interface FieldInfo {
  id?: string;
  "aria-invalid"?: boolean;
  "aria-describedby"?: string;
}

const FieldContext = createContext<FieldInfo>({});

export function useField(): FieldInfo {
  return useContext(FieldContext);
}

interface Props {
  label: string;
  hint?: ReactNode;
  error?: string;
  children: ReactNode;
}

export function Field({ label, hint, error, children }: Props) {
  const id = useId();
  const note = `${id}-note`;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block font-medium">
        {label}
      </label>
      <FieldContext value={{ id, "aria-invalid": Boolean(error), "aria-describedby": error || hint ? note : undefined }}>
        {children}
      </FieldContext>
      {(error || hint) && (
        <p id={note} className={`mt-1.5 text-[15px] ${error ? "text-danger" : "text-soft"}`}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}
