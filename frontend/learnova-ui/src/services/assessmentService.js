
import api from "./api";

// Get published assessments for an enrolled course
export const getCourseAssessments = async (courseId, search = "") => {
  const response = await api.get(
    `/assessments/course/${courseId}`,
    {
      params: search.trim()
        ? { search: search.trim() }
        : {},
    }
  );

  return response.data;
};

// Start or resume an assessment
export const startAssessment = async (assessmentId) => {
  const response = await api.post(
    `/assessments/${assessmentId}/start`
  );

  return response.data;
};

// Get questions during an active attempt
export const getAttemptQuestions = async (assessmentId) => {
  const response = await api.get(
    `/assessments/${assessmentId}/attempt/questions`
  );

  return response.data;
};

// Submit assessment answers
export const submitAssessment = async (assessmentId, answers) => {
  const response = await api.post(
    `/assessments/${assessmentId}/submit`,
    {
      answers: answers.map((answer) => ({
        question_id: answer.question_id,
        selected_answer: answer.selected_answer,
      })),
    }
  );

  return response.data;
};

// Get released assessment result
export const getAssessmentResult = async (assessmentId) => {
  const response = await api.get(
    `/assessments/${assessmentId}/result`
  );

  return response.data;
};
