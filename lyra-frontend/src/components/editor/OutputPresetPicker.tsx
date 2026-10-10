import { MonitorIcon, RectangleVerticalIcon, SmartphoneIcon, SquareIcon } from "lucide-react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { OUTPUT_PRESETS, TIERS, type PresetId, type Tier } from "@/lib/presets"
import { useEditorStore } from "@/stores/editorStore"

const ICONS: Record<PresetId, React.ReactNode> = {
  desktop: <MonitorIcon />,
  mobile: <SmartphoneIcon />,
  square: <SquareIcon />,
  portrait: <RectangleVerticalIcon />,
}

/** Video screen size (ADR 0009). */
export function OutputPresetPicker() {
  const output = useEditorStore((s) => s.output)
  const setOutput = useEditorStore((s) => s.setOutput)
  const current = OUTPUT_PRESETS.find((p) => p.id === output.preset)!

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>Video size</CardTitle>
        <CardDescription>
          {current.aspect} · {current.useCase}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <ToggleGroup
          aria-label="Video size"
          variant="outline"
          spacing={1}
          className="grid w-full grid-cols-2"
          value={[output.preset]}
          onValueChange={(value) => {
            // Ignore deselection: exactly one preset is always active.
            const next = value[0] as PresetId | undefined
            if (next) setOutput(next, output.tier)
          }}
        >
          {OUTPUT_PRESETS.map((preset) => (
            <ToggleGroupItem key={preset.id} value={preset.id} className="h-auto justify-start gap-2 py-2">
              {ICONS[preset.id]}
              <span className="flex flex-col items-start leading-tight">
                <span>{preset.label}</span>
                <span className="text-[10px] text-muted-foreground">{preset.aspect}</span>
              </span>
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        <div className="flex items-center justify-between gap-2">
          <Label htmlFor="output-tier">Resolution</Label>
          <Select value={output.tier} onValueChange={(tier) => tier && setOutput(output.preset, tier as Tier)}>
            <SelectTrigger id="output-tier" className="min-w-36">
              <SelectValue>{() => `${output.tier} · ${output.width}×${output.height}`}</SelectValue>
            </SelectTrigger>
            <SelectContent>
              {TIERS.map((tier) => {
                const [w, h] = current.tiers[tier]
                return (
                  <SelectItem key={tier} value={tier}>
                    {tier} · {w}×{h}
                  </SelectItem>
                )
              })}
            </SelectContent>
          </Select>
        </div>
      </CardContent>
    </Card>
  )
}
