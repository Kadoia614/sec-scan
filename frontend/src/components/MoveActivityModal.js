import React, { useState, useEffect } from "react";
import { ArrowRight, Check, X } from "lucide-react";
import { Button } from "components/ui/button";
import { useI18n } from "i18n";
import api from "lib/api";

export default function MoveActivityModal({
  pentestId,
  activityId,
  onClose,
  onMoved,
  currentOwaspItemId,
  currentTechniqueId,
}) {
  const { t, tf } = useI18n();
  const [owaspNav, setOwaspNav] = useState([]);
  const [mitreNav, setMitreNav] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [target, setTarget] = useState("");

  useEffect(() => {
    Promise.all([
      api.get(`/api/pentests/${pentestId}/owasp-nav/`).catch(() => ({ data: [] })),
      api.get(`/api/pentests/${pentestId}/mitre-nav/`).catch(() => ({ data: [] })),
    ]).then(([owaspRes, mitreRes]) => {
      setOwaspNav(owaspRes.data);
      setMitreNav(mitreRes.data);
      setLoading(false);
    });
  }, [pentestId]);

  const handleMove = async () => {
    if (!target) return;

    // Determine if target is owasp_item or technique
    let isOwasp = false;
    for (const fw of owaspNav) {
      if (fw.items.some((item) => item.id === target)) {
        isOwasp = true;
        break;
      }
    }

    const payload = isOwasp
      ? { owasp_item: target, technique: null }
      : { technique: target, owasp_item: null };

    setSaving(true);
    try {
      await api.patch(
        `/api/pentests/${pentestId}/activities/${activityId}/`,
        payload
      );
      onMoved();
    } catch {
      // error
    } finally {
      setSaving(false);
    }
  };

  const hasOwasp = owaspNav.length > 0;
  const hasMitre = mitreNav.length > 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-background border border-border rounded-lg shadow-lg w-full max-w-md mx-4">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <div className="flex items-center gap-2">
            <ArrowRight className="h-4 w-4 text-muted-foreground" />
            <h2 className="text-sm font-semibold">{t("moveActivity.title")}</h2>
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-foreground transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-4">
          {loading ? (
            <div className="flex justify-center py-6">
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-primary" />
            </div>
          ) : (
            <>
              <p className="text-xs text-muted-foreground mb-3">
                {t("moveActivity.prompt")}
              </p>
              <select
                value={target}
                onChange={(e) => setTarget(e.target.value)}
                className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
              >
                <option value="">{t("moveActivity.selectTarget")}</option>
                {hasOwasp &&
                  owaspNav.map((fw) => (
                    <optgroup key={fw.id} label={fw.name}>
                      {fw.items
                        .filter((item) => item.id !== currentOwaspItemId)
                        .map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.owasp_id} — {item.name}
                          </option>
                        ))}
                    </optgroup>
                  ))}
                {hasMitre &&
                  mitreNav.map((tactic) => (
                    <optgroup
                      key={tactic.id}
                      label={tf("moveActivity.mitreGroup", { name: tactic.name })}
                    >
                      {tactic.techniques
                        .filter((tech) => tech.id !== currentTechniqueId)
                        .map((tech) => (
                          <option key={tech.id} value={tech.id}>
                            {tech.mitre_id} — {tech.name}
                          </option>
                        ))}
                    </optgroup>
                  ))}
              </select>
            </>
          )}
        </div>

        <div className="flex justify-end gap-2 p-4 border-t border-border">
          <Button variant="outline" size="sm" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button
            size="sm"
            disabled={!target || saving}
            onClick={handleMove}
          >
            {saving ? (
              <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-current mr-2" />
            ) : (
              <Check className="h-4 w-4 mr-2" />
            )}
            {t("moveActivity.move")}
          </Button>
        </div>
      </div>
    </div>
  );
}
