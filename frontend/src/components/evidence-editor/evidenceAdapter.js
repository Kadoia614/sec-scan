import api from "../../lib/api";

/**
 * Binds the document editor to a resource's evidence endpoints.
 *
 * The editor never builds URLs itself, so the same component can later serve
 * retests and detections once their APIs gain content and ordering support.
 */
export function createActivityEvidenceAdapter({ pentestId, activityId }) {
  const base = `/api/pentests/${pentestId}/activities/${activityId}/evidences`;

  return {
    async loadDocument() {
      const res = await api.get(`${base}/document/`);
      return res.data;
    },

    async saveDocument({ blocks, knownIds }) {
      const res = await api.post(`${base}/document/`, {
        blocks,
        known_ids: knownIds,
      });
      return res.data;
    },

    /** Images are uploaded the moment they are pasted or dropped: the save
     *  payload stays text-only and the user sees the real image right away. */
    async uploadImage(file) {
      const formData = new FormData();
      formData.append("file", file);
      const res = await api.post(`${base}/`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return res.data;
    },

    async deleteEvidence(evidenceId) {
      await api.delete(`${base}/${evidenceId}/`);
    },
  };
}

export default createActivityEvidenceAdapter;
