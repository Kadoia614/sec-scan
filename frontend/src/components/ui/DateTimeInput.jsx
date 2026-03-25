import React, { useCallback } from "react";
import { cn } from "lib/utils";
import { parsePastedDateTime } from "lib/parsePastedDateTime";

/**
 * Enhanced date/time input that supports Ctrl+V paste from common formats.
 *
 * For type="date" + type="time" combos (split fields), pass onDateChange/onTimeChange
 * and the sibling setter via the respective prop so paste of a full datetime fills both.
 *
 * Props:
 *   type         - "date" | "time" | "datetime-local"
 *   value        - current value
 *   onChange     - standard onChange handler (receives synthetic-like event)
 *   onParsed     - optional callback({ date?, time?, datetime? }) for custom handling
 *   onSiblingTime - setter for the sibling time field (when this is a date field paired with a time field)
 *   onSiblingDate - setter for the sibling date field (when this is a time field paired with a date field)
 *   variant      - "input" (shadcn Input style) | "plain" (raw input style, pass className)
 *   error        - show error border
 *   ...rest      - passed to <input>
 */
const DateTimeInput = React.forwardRef(
  ({ className, type = "date", value, onChange, onParsed, onSiblingTime, onSiblingDate, variant = "input", error, ...props }, ref) => {

    const handlePaste = useCallback((e) => {
      const text = e.clipboardData?.getData("text/plain");
      if (!text) return;

      const result = parsePastedDateTime(text, type);
      if (!result) return;

      e.preventDefault();

      if (onParsed) {
        onParsed(result);
        return;
      }

      // Build a synthetic event-like object for onChange
      const fireChange = (val) => {
        if (onChange) {
          onChange({ target: { value: val } });
        }
      };

      if (type === "date" && result.date) {
        fireChange(result.date);
        // If the pasted text also had a time and we have a sibling setter, fill it
        if (result.time && onSiblingTime) {
          onSiblingTime(result.time);
        }
      } else if (type === "time" && result.time) {
        fireChange(result.time);
        if (result.date && onSiblingDate) {
          onSiblingDate(result.date);
        }
      } else if (type === "datetime-local" && result.datetime) {
        fireChange(result.datetime);
      }
    }, [type, onChange, onParsed, onSiblingTime, onSiblingDate]);

    const baseStyles = variant === "input"
      ? cn(
          "flex h-10 w-full rounded-md border border-input bg-background text-foreground px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 transition-colors",
          error && "border-red-500 focus-visible:ring-red-500",
          className
        )
      : cn(className);

    return (
      <input
        ref={ref}
        type={type}
        value={value}
        onChange={onChange}
        onPaste={handlePaste}
        className={baseStyles}
        {...props}
      />
    );
  }
);

DateTimeInput.displayName = "DateTimeInput";

export { DateTimeInput };
