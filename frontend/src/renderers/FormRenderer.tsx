import { useState, type FormEvent } from "react";
import type { ExploreRequest, FormField } from "../contract";
import type { RendererProps } from "./registry";

type Values = Partial<Record<FormField["name"], string>>;

function initialValues(fields: FormField[]): Values {
  return Object.fromEntries(fields.map((field) => [field.name, field.default]));
}

export function FormRenderer({ block, actions }: RendererProps<"form">) {
  const [values, setValues] = useState<Values>(() => initialValues(block.fields));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    // The keys and the view come from the typed contract; the HTTP adapter
    // validates the request again before it leaves the browser.
    actions.explore({ ...values, view: block.result_view } as ExploreRequest);
  };

  return (
    <form className="card form-block" onSubmit={submit} aria-label={block.title}>
      <h3>{block.title}</h3>
      {block.description && <p className="muted">{block.description}</p>}
      <div className="form-grid">
        {block.fields.map((field) => (
          <label key={field.name}>
            <span>{field.label}</span>
            <select
              value={values[field.name]}
              onChange={(event) => setValues({ ...values, [field.name]: event.target.value })}
            >
              {field.options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <button type="submit">{block.submit_label}</button>
    </form>
  );
}
