import { useEditorState } from "@tiptap/react";
import {
  Bold,
  Code,
  Heading1,
  Heading2,
  IndentDecrease,
  IndentIncrease,
  Italic,
  List,
  ListOrdered,
  Pilcrow,
  Redo2,
  Undo2,
} from "lucide-react";

function Button({ icon: Icon, label, active, disabled, onClick }) {
  return (
    <button
      type="button"
      title={label}
      aria-label={label}
      disabled={disabled}
      onMouseDown={(e) => e.preventDefault()}
      onClick={onClick}
      className={`flex h-8 w-8 items-center justify-center rounded-md transition-colors disabled:opacity-30 ${
        active
          ? "bg-primary/15 text-primary"
          : "text-muted-foreground hover:bg-muted hover:text-foreground"
      }`}
    >
      <Icon className="h-4 w-4" />
    </button>
  );
}

const Divider = () => <div className="mx-1 h-5 w-px bg-border" />;

/** Formatting bar that floats above the page, as in the reference design. */
export default function FloatingToolbar({ editor }) {
  const state = useEditorState({
    editor,
    // The selector also runs while the editor is being torn down (unmount, or
    // the remount that follows an auth refresh). A destroyed editor has no
    // command manager, and calling can() on it throws hard enough to blank the
    // whole page — hence the guard.
    selector: ({ editor: e }) => {
      if (!e || e.isDestroyed || !e.commandManager) return null;
      return {
        paragraph: e.isActive("paragraph"),
        h1: e.isActive("heading", { level: 1 }),
        h2: e.isActive("heading", { level: 2 }),
        bold: e.isActive("bold"),
        italic: e.isActive("italic"),
        code: e.isActive("code"),
        bulletList: e.isActive("bulletList"),
        orderedList: e.isActive("orderedList"),
        inList: e.isActive("listItem"),
        canUndo: e.can().undo(),
        canRedo: e.can().redo(),
      };
    },
  });

  if (!editor || !state) return null;
  const chain = () => editor.chain().focus();

  return (
    <div className="sticky top-0 z-20 flex justify-center py-3">
      <div className="flex items-center gap-0.5 rounded-xl border border-border bg-card px-2 py-1.5 shadow-lg">
        <Button
          icon={Undo2}
          label="Desfazer"
          disabled={!state.canUndo}
          onClick={() => chain().undo().run()}
        />
        <Button
          icon={Redo2}
          label="Refazer"
          disabled={!state.canRedo}
          onClick={() => chain().redo().run()}
        />
        <Divider />
        <Button
          icon={Pilcrow}
          label="Texto"
          active={state.paragraph}
          onClick={() => chain().setParagraph().run()}
        />
        <Button
          icon={Heading1}
          label="Título 1"
          active={state.h1}
          onClick={() => chain().toggleHeading({ level: 1 }).run()}
        />
        <Button
          icon={Heading2}
          label="Título 2"
          active={state.h2}
          onClick={() => chain().toggleHeading({ level: 2 }).run()}
        />
        <Divider />
        <Button
          icon={Bold}
          label="Negrito"
          active={state.bold}
          onClick={() => chain().toggleBold().run()}
        />
        <Button
          icon={Italic}
          label="Itálico"
          active={state.italic}
          onClick={() => chain().toggleItalic().run()}
        />
        <Button
          icon={Code}
          label="Código inline"
          active={state.code}
          onClick={() => chain().toggleCode().run()}
        />
        <Divider />
        <Button
          icon={List}
          label="Lista"
          active={state.bulletList}
          onClick={() => chain().toggleBulletList().run()}
        />
        <Button
          icon={ListOrdered}
          label="Lista numerada"
          active={state.orderedList}
          onClick={() => chain().toggleOrderedList().run()}
        />
        <Button
          icon={IndentIncrease}
          label="Aumentar recuo (Tab)"
          disabled={!state.inList}
          onClick={() => chain().sinkListItem("listItem").run()}
        />
        <Button
          icon={IndentDecrease}
          label="Diminuir recuo (Shift+Tab)"
          disabled={!state.inList}
          onClick={() => chain().liftListItem("listItem").run()}
        />
      </div>
    </div>
  );
}
