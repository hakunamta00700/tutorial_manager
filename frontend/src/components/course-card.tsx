import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Course } from "@/lib/types";

export function CourseCard({ course }: { course: Course }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">{course.title}</h2>
          <Badge>{course.language}</Badge>
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-slate-600">{course.description || "설명이 아직 없습니다."}</p>
        <div className="mt-4">
          <Link href={`/courses/${course.slug}`}>
            <Button>코스 상세 보기</Button>
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

