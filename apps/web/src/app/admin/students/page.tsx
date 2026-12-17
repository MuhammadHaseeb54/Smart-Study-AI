"use client";

import type { AcademicClass, AdminStudentSummary } from "@smartstudy/shared-types";
import { Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { adminApi, getApiErrorMessage } from "@/lib/api-client";
import { formatDateReadable } from "@/lib/utils";

export default function AdminStudentsPage() {
  const [students, setStudents] = useState<AdminStudentSummary[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [search, setSearch] = useState("");
  const [classFilter, setClassFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [list, clsList] = await Promise.all([
        adminApi.getStudents({
          search: search.trim() || undefined,
          class_id: classFilter || undefined,
        }),
        adminApi.listClasses(),
      ]);
      setStudents(list);
      setClasses(clsList);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load student accounts."));
    } finally {
      setLoading(false);
    }
  }, [search, classFilter]);

  useEffect(() => {
    void loadStudents();
  }, [loadStudents]);

  const toggleActive = async (student: AdminStudentSummary) => {
    setBusyId(student.id);
    setError(null);
    try {
      const updated = await adminApi.updateStudentStatus(student.id, !student.is_active);
      setStudents((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to update account status."));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">Student Accounts</h1>
          <p className="mt-1 text-sm text-brand-muted">
            View registered students, onboarding status, academic selections, and account status.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        <Card>
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <CardTitle>All Students ({students.length})</CardTitle>
            <div className="flex flex-wrap gap-2.5">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search name or email..."
                  className="h-10 w-60 pl-9"
                />
              </div>
              <select
                value={classFilter}
                onChange={(e) => setClassFilter(e.target.value)}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium text-brand-ink focus:border-brand-blue focus:outline-none"
              >
                <option value="">All Classes</option>
                {classes.map((cls) => (
                  <option key={cls.id} value={cls.id}>
                    {cls.name}
                  </option>
                ))}
              </select>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="py-12">
                <Spinner label="Loading students..." />
              </div>
            ) : students.length === 0 ? (
              <p className="py-10 text-center text-sm text-brand-muted">
                No student accounts match your filter.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                    <tr>
                      <th className="py-3 pr-4">Student</th>
                      <th className="py-3 pr-4">Class / Board</th>
                      <th className="py-3 pr-4">Session</th>
                      <th className="py-3 pr-4">Onboarding</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3 pr-4">Registered</th>
                      <th className="py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-brand-cream-dark/60">
                    {students.map((stu) => (
                      <tr key={stu.id}>
                        <td className="py-3.5 pr-4">
                          <p className="font-bold text-brand-ink">{stu.full_name}</p>
                          <p className="text-xs text-brand-muted">{stu.email}</p>
                        </td>
                        <td className="py-3.5 pr-4">
                          {stu.class_name ? (
                            <div>
                              <p className="font-semibold">{stu.class_name}</p>
                              <p className="text-xs text-brand-muted">{stu.board_name}</p>
                            </div>
                          ) : (
                            <span className="text-brand-muted">—</span>
                          )}
                        </td>
                        <td className="py-3.5 pr-4">{stu.session_name ?? "—"}</td>
                        <td className="py-3.5 pr-4">
                          <Badge variant={stu.onboarding_completed ? "green" : "cream"}>
                            {stu.onboarding_completed
                              ? `Done (${stu.subjects_count} subj)`
                              : "Pending"}
                          </Badge>
                        </td>
                        <td className="py-3.5 pr-4">
                          <Badge variant={stu.is_active ? "blue" : "coral"}>
                            {stu.is_active ? "Active" : "Inactive"}
                          </Badge>
                        </td>
                        <td className="py-3.5 pr-4 text-brand-muted">
                          {formatDateReadable(stu.created_at)}
                        </td>
                        <td className="py-3.5 text-right">
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={busyId === stu.id}
                            onClick={() => void toggleActive(stu)}
                          >
                            {stu.is_active ? "Deactivate" : "Activate"}
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AdminShell>
  );
}
