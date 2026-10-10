import { useId, useRef, useState, type DragEvent, type ReactNode } from "react"
import { cn } from "@/lib/utils"

interface FileDropProps {
  label: string
  hint: string
  accept: string
  icon: ReactNode
  disabled?: boolean
  onFile: (file: File) => void
}

/** Drag-and-drop zone that is also a keyboard-operable file picker. */
export function FileDrop({ label, hint, accept, icon, disabled, onFile }: FileDropProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const onDrop = (event: DragEvent) => {
    event.preventDefault()
    setDragging(false)
    const file = event.dataTransfer.files[0]
    if (file && !disabled) onFile(file)
  }

  return (
    <label
      htmlFor={inputId}
      onDragOver={(e) => {
        e.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      className={cn(
        "flex cursor-pointer items-center gap-3 rounded-lg border border-dashed p-3 text-xs transition-colors",
        "hover:border-ring hover:bg-muted/50 has-focus-visible:border-ring has-focus-visible:ring-2 has-focus-visible:ring-ring/30",
        dragging && "border-primary bg-primary/5",
        disabled && "pointer-events-none opacity-50"
      )}
    >
      <span className="text-muted-foreground" aria-hidden>
        {icon}
      </span>
      <span className="flex flex-col">
        <span className="font-medium">{label}</span>
        <span className="text-muted-foreground">{hint}</span>
      </span>
      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept={accept}
        disabled={disabled}
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onFile(file)
          // Allow re-selecting the same file after an error.
          e.target.value = ""
        }}
      />
    </label>
  )
}
