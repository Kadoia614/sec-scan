import { Extension } from "@tiptap/core";

/**
 * Carries the id of the evidence a rich-text block came from.
 *
 * The document is a flat list of blocks that must be written back to
 * ActivityEvidence rows. Stamping the source id on every top-level rich-text
 * node lets the save step give a run of paragraphs back to the very evidence it
 * was loaded from, instead of deleting and recreating rows on every save.
 *
 * `rendered: false` keeps the attribute in the JSON but out of the HTML.
 */
export const EvidenceBlockId = Extension.create({
  name: "evidenceBlockId",

  addGlobalAttributes() {
    return [
      {
        types: [
          "paragraph",
          "heading",
          "bulletList",
          "orderedList",
          "codeBlock",
        ],
        attributes: {
          evidenceId: {
            default: null,
            rendered: false,
          },
        },
      },
    ];
  },
});

export default EvidenceBlockId;
