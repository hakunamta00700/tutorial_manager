import axios from "axios";
import { Course } from "./types";

const baseURL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
const client = axios.create({ baseURL });

export async function getCourses(): Promise<Course[]> {
  const response = await client.get<Course[]>("/courses/");
  return response.data;
}

export async function getCourse(slug: string): Promise<Course> {
  const response = await client.get<Course[]>(`/courses/?slug=${slug}`);
  const list = response.data;
  const found = list.find((course) => course.slug === slug);
  if (!found) {
    throw new Error("course not found");
  }
  return found;
}

export async function checkStageAccess(stageId: number): Promise<{ can_access: boolean } > {
  const response = await client.get<{ can_access: boolean }>(`/stages/${stageId}/access/`);
  return response.data;
}

