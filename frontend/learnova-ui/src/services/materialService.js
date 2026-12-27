
import api from "./api";

// Get learning materials for an enrolled course
export const getCourseMaterials = async (
  courseId,
  search = "",
  fileType = ""
) => {
  const response = await api.get(
    `/materials/course/${courseId}`,
    {
      params: {
        ...(search.trim() && { search: search.trim() }),
        ...(fileType && { file_type: fileType }),
      },
    }
  );

  return response.data;
};

// Download a learning material
export const downloadMaterial = async (materialId, title) => {
  const response = await api.get(
    `/materials/${materialId}/download`,
    {
      responseType: "blob",
    }
  );

  const blob = new Blob([response.data]);

  const url = window.URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = title || `material-${materialId}`;

  document.body.appendChild(link);
  link.click();

  link.remove();
  window.URL.revokeObjectURL(url);

  return true;
};
