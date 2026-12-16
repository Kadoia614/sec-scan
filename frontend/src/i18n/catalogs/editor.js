// Catálogo: editor de documento de evidências (página e editor rich-text TipTap).
// EN é o fallback: toda chave existe em EN. Chaves planas, namespace por ponto.
// Prefixos: editor.  evidence.
// Reaproveita chaves common.* (back, saving, delete).
const editor = {
  en: {
    // ----- Page -----
    "editor.pageTitle": "Evidence document",

    // ----- Block type labels (type menu / insert menu) -----
    "editor.block.text": "Text",
    "editor.block.heading1": "Heading 1",
    "editor.block.heading2": "Heading 2",
    "editor.block.bulletList": "List",
    "editor.block.orderedList": "Numbered list",
    "editor.block.note": "Note",
    "editor.block.code": "Code",
    "editor.block.image": "Image",

    // ----- Editor chrome -----
    "editor.placeholder": "Start writing or click + to insert an element",
    "editor.changeType": "Change type",
    "editor.insertAbove": "Insert above",
    "editor.insertBelow": "Insert below",
    "editor.duplicate": "Duplicate",
    "editor.insertElement": "Insert element",
    "editor.dragToMove": "Drag to move",
    "editor.moreActions": "More actions",
    "editor.actions": "Actions",

    // ----- Save status -----
    "editor.retry": "Try again",
    "editor.pendingChanges": "Pending changes",
    "editor.autosaved": "Saved automatically",
    "editor.conflictNotice":
      "{n} evidence item(s) were added by someone else while the document was open and have been appended to the end.",

    // ----- Image / note -----
    "evidence.enlarge": "Enlarge",
    "evidence.imageUnavailable": "Image unavailable",
    "evidence.describeImage": "Describe the image",
    "evidence.notePlaceholder": "Note",

    // ----- Errors -----
    "editor.errorUploadImage": "Failed to upload the image.",
    "editor.errorLoad": "Failed to load the evidence.",
    "editor.errorSave": "Failed to save the document.",
  },
  "pt-br": {
    // ----- Page -----
    "editor.pageTitle": "Documento de evidências",

    // ----- Block type labels (type menu / insert menu) -----
    "editor.block.text": "Texto",
    "editor.block.heading1": "Título 1",
    "editor.block.heading2": "Título 2",
    "editor.block.bulletList": "Lista",
    "editor.block.orderedList": "Lista numerada",
    "editor.block.note": "Nota",
    "editor.block.code": "Código",
    "editor.block.image": "Imagem",

    // ----- Editor chrome -----
    "editor.placeholder": "Comece a escrever ou clique em + para inserir um elemento",
    "editor.changeType": "Alterar tipo",
    "editor.insertAbove": "Inserir acima",
    "editor.insertBelow": "Inserir abaixo",
    "editor.duplicate": "Duplicar",
    "editor.insertElement": "Inserir elemento",
    "editor.dragToMove": "Arrastar para mover",
    "editor.moreActions": "Mais ações",
    "editor.actions": "Ações",

    // ----- Save status -----
    "editor.retry": "Tentar novamente",
    "editor.pendingChanges": "Alterações pendentes",
    "editor.autosaved": "Salvo automaticamente",
    "editor.conflictNotice":
      "{n} evidência(s) foram adicionadas por outra pessoa enquanto o documento estava aberto e foram anexadas ao final.",

    // ----- Image / note -----
    "evidence.enlarge": "Ampliar",
    "evidence.imageUnavailable": "Imagem indisponível",
    "evidence.describeImage": "Descreva a imagem",
    "evidence.notePlaceholder": "Observação",

    // ----- Errors -----
    "editor.errorUploadImage": "Erro ao enviar a imagem.",
    "editor.errorLoad": "Erro ao carregar as evidências.",
    "editor.errorSave": "Erro ao salvar o documento.",
  },
};

export default editor;
