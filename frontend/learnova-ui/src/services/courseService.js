
import api from "./api";

// Get all courses available for enrollment
export const getAvailableCourses = async (search = "") => {
  const response = await api.get("/courses/available", {
    params: search.trim() ? { search: search.trim() } : {},
  });

  return response.data;
};

// Get courses in which the student is enrolled
export const getEnrolledCourses = async (search = "") => {
  const response = await api.get("/courses/enrolled", {
    params: search.trim() ? { search: search.trim() } : {},
  });

  return response.data;
};

// Enroll student in a course
export const enrollInCourse = async (courseId) => {
  const response = await api.post(
    `/courses/${courseId}/enroll`
  );

  return response.data;
};
