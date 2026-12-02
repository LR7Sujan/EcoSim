import { useId, type ComponentProps } from 'react'

type FieldProps = Omit<ComponentProps<'input'>, 'id' | 'type'> & { label: string }

export function TextInput({ label, ...props }: FieldProps) {
  const id = useId()
  return (
    <div className="ws-field">
      <label htmlFor={id}>{label}</label>
      <input {...props} id={id} type="text" />
    </div>
  )
}

export function Slider({ label, ...props }: FieldProps) {
  const id = useId()
  return (
    <div className="ws-field">
      <label htmlFor={id}>{label}</label>
      <input {...props} id={id} type="range" />
    </div>
  )
}
