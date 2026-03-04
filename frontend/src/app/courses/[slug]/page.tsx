import { getCourse, checkStageAccess } from "@/lib/api";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Stage } from "@/lib/types";

export default async function CourseDetailPage({ params }: { params: { slug: string } }) {
  const course = await getCourse(params.slug);
  type AccessibleStage = Stage & { can_access: boolean };
  const accessPerCohort = await Promise.all(
    course.cohorts.map(async (cohort) => ({
      cohortId: cohort.id,
      stages: (await Promise.all(
        cohort.stages.map(async (stage) => ({
          ...stage,
          can_access: (await checkStageAccess(stage.id)).can_access,
        }))
      )) as AccessibleStage[],
    }))
  );
  const accessMap = new Map<number, AccessibleStage[]>(
    accessPerCohort.map((cohort) => [cohort.cohortId, cohort.stages])
  );

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">{course.title}</h1>
        <p className="text-sm text-slate-600">언어: {course.language}</p>
      </div>

      {course.cohorts.map((cohort) => (
        <Card key={cohort.id}>
          <CardHeader>
            <div className="flex justify-between">
              <h2 className="font-semibold">{cohort.name}</h2>
              <span>반 입장: {cohort.is_published ? "오픈" : "준비중"}</span>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-600">{cohort.description}</p>
            <div className="mt-3 space-y-2">
              {accessMap.get(cohort.id)?.map((stage) => (
                <div className="flex items-center justify-between rounded border p-2" key={stage.id}>
                  <div>
                    <p className="font-medium">
                      Step {stage.number} - {stage.title}
                    </p>
                    <p className="text-xs text-slate-500">{stage.learning_objective}</p>
                  </div>
                  <span className="text-sm">{stage.can_access ? "학습 가능" : "진입 권한 필요"}</span>
                  <Button size="sm" variant="outline">
                    시작
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
