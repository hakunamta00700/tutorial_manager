export type Course = {
  id: number;
  title: string;
  slug: string;
  language: string;
  description: string;
  is_published: boolean;
  cohorts: Cohort[];
};

export type Cohort = {
  id: number;
  name: string;
  slug: string;
  description: string;
  order: number;
  is_published: boolean;
  stages: Stage[];
};

export type Stage = {
  id: number;
  number: number;
  title: string;
  learning_objective: string;
  stage_type: string;
  order: number;
  is_free: boolean;
  is_published: boolean;
};
