import { CourseCard } from "@/components/course-card";
import { getCourses } from "@/lib/api";

export default async function HomePage() {
  const courses = await getCourses();

  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-bold">운영 가능한 코스 목록</h1>
      {courses.map((course) => (
        <CourseCard key={course.id} course={course} />
      ))}
    </div>
  );
}

