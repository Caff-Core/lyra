import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import type { Motion } from "@/lib/effects"
import { useEditorStore } from "@/stores/editorStore"

const OPTIONS: { value: Motion; label: string; hint: string }[] = [
  { value: "none", label: "None", hint: "Static text with a soft fade" },
  { value: "wave", label: "Wave", hint: "Letters ripple up and down" },
  { value: "wobble", label: "Wobble", hint: "The line tilts and sways" },
]

/** Default motion for all lines. Fine-tuning and per-line overrides arrive with the effect panel. */
export function MotionPicker() {
  const motion = useEditorStore((s) => s.defaultEffect.motion)
  const updateDefaultEffect = useEditorStore((s) => s.updateDefaultEffect)
  const hint = OPTIONS.find((o) => o.value === motion)!.hint

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>Effect</CardTitle>
        <CardDescription>{hint}</CardDescription>
      </CardHeader>
      <CardContent>
        <ToggleGroup
          aria-label="Lyric motion"
          variant="outline"
          spacing={1}
          className="grid w-full grid-cols-3"
          value={[motion]}
          onValueChange={(value) => {
            const next = value[0] as Motion | undefined
            if (next) updateDefaultEffect({ motion: next })
          }}
        >
          {OPTIONS.map((o) => (
            <ToggleGroupItem key={o.value} value={o.value}>
              {o.label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </CardContent>
    </Card>
  )
}
