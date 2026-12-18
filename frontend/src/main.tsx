import { createRoot } from "react-dom/client";
import {
  createBrowserRouter,
  Link,
  Navigate,
  NavLink,
  RouterProvider,
  useLocation,
  useNavigate,
  useRoutes,
} from "react-router-dom";
import {
  QueryClientProvider,
  useMutation,
  useQuery,
} from "@tanstack/react-query";
import {
  ApiError,
  cache,
  request,
  useGet,
  type Actor,
  type Items,
  type Role,
} from "./api/client";
import { Brand, Problem, Icon } from "./components/Common";
import { label } from "./lib/dates";
import { Privacy } from "./pages/Privacy";
import { SchedulePage } from "./pages/Schedule";
import { Responses, Availability } from "./pages/Availability";
import {
  AuditLog,
  Handoffs,
  Hours,
  People,
  Policy,
  OpenOffers,
} from "./pages/Operations";
import { JobRoles } from "./pages/JobRoles";
import "./theme.css";

function Login() {
  const signIn = useMutation({
    mutationFn: (form: FormData) =>
      request<Actor>("/auth/login", "POST", Object.fromEntries(form)),
    onSuccess: (actor) => {
      cache.removeQueries({ predicate: (q) => q.queryKey[0] !== "/auth/me" });
      cache.setQueryData(["/auth/me"], actor);
    },
  });
  return (
    <main className="login">
      <section className="splash">
        <Brand />
        <div>
          <div className="kicker">Team scheduling</div>
          <h1>
            Every shift
            <br />
            in its place<span>.</span>
          </h1>
          <div className="graphic" aria-hidden="true">
            {["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"].map((day, i) => (
              <div key={day}>
                <small>{day}</small>
                <i
                  style={{
                    top: [62, 131, 91, 51, 112, 150, 74][i],
                    height: [100, 88, 87, 69, 100, 72, 85][i],
                  }}
                />
              </div>
            ))}
            <svg viewBox="0 0 400 200" fill="none" preserveAspectRatio="none">
              <path
                d="M31 120Q95 195 145 130T258 118T370 85"
                stroke="white"
                strokeOpacity=".75"
                strokeDasharray="3 5"
                strokeWidth="1.5"
              />
              <circle cx="31" cy="120" r="4" fill="white" />
              <path d="M358 85h12v11" stroke="white" strokeWidth="2" />
            </svg>
          </div>
        </div>
        <small>ShiftFlow &nbsp; / &nbsp; Beta workspace</small>
      </section>
      <section className="signin">
        <Link className="privacy" to="/privacy">
          Privacy notice
        </Link>
        <div>
          <div className="kicker">Team access</div>
          <h1>Welcome back</h1>
          <p>Sign in to your ShiftFlow workspace.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              signIn.mutate(new FormData(e.currentTarget));
            }}
          >
            <label>
              Work email
              <input
                name="email"
                type="email"
                placeholder="name@example.com"
                required
                autoComplete="username"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                name="password"
                required
                placeholder="Enter your password"
                autoComplete="current-password"
              />
            </label>
            <Problem error={signIn.error} />
            <button disabled={signIn.isPending}>
              {signIn.isPending ? "Signing in…" : "Sign in"}
              <Icon name="arrow" />
            </button>
          </form>
          <details>
            <summary>Demo accounts</summary>
            <p>
              Manager · manager.a@example.com
              <br />
              Employees · employee.01@example.com and employee.02@example.com
              <br />
              HR · hr.admin@example.com
            </p>
            <small>Use the seed account password from local setup.</small>
          </details>
        </div>
      </section>
    </main>
  );
}
function Workspace({ actor }: { actor: Actor }) {
  const path = useLocation().pathname,
    employee = actor.system_role === "EMPLOYEE";
  const navigate = useNavigate();
  const logout = useMutation({
    mutationFn: () => request<void>("/auth/logout", "POST"),
    onSuccess: () => {
      cache.removeQueries({ predicate: (q) => q.queryKey[0] !== "/auth/me" });
      void navigate("/login", { replace: true });
      cache.setQueryData(["/auth/me"], null);
    },
  });
  const roles = useGet<Items<Role>>(
    "/users/" + actor.id + "/qualifications",
    employee,
  );
  const menu = employee
    ? ([
        ["/employee/schedule", "schedule", "My schedule", SchedulePage],
        ["/employee/handoffs", "handoffs", "Handoffs", Handoffs],
        ["/employee/hours", "hours", "My hours", Hours],
      ] as const)
    : ([
        ["/staff/schedules", "schedule", "Schedules", SchedulePage],
        ["/staff/handoffs", "handoffs", "Handoffs", Handoffs],
        ["/staff/hours", "hours", "Weekly hours", Hours],
        ["/staff/audit", "audit", "Audit log", AuditLog],
        ["/staff/employees", "people", "Team", People],
        ["/staff/job-roles", "roles", "Job roles", JobRoles],
        ["/staff/policy", "policy", "Policy", Policy],
      ] as const);
  const page = useRoutes([
    ...menu.map(([path, , , Page]) => ({
      path,
      element: <Page actor={actor} />,
    })),
    ...(employee
      ? [
          {
            path: "/employee/availability/:scheduleId",
            element: <Availability />,
          },
          { path: "/employee/handoffs/open", element: <OpenOffers /> },
        ]
      : [
          {
            path: "/staff/schedules/:scheduleId",
            element: <SchedulePage actor={actor} />,
          },
          {
            path: "/staff/schedules/:scheduleId/slots/:slotId/availability",
            element: <Responses />,
          },
        ]),
    {
      path: "*",
      element: (
        <Navigate
          replace
          to={actor.system_role === "HR_ADMIN" ? "/staff/policy" : menu[0][0]}
        />
      ),
    },
  ]);
  return (
    <div className="workspace">
      <aside>
        <Brand />
        <div className="kicker">Workspace</div>
        <nav>
          {menu.map(([href, icon, name]) => (
            <NavLink key={href} to={href}>
              <Icon name={icon} />
              {name}
            </NavLink>
          ))}
        </nav>
        <div className="asideFoot">
          <div className="user">
            <div className="initials">
              {actor.full_name
                .split(" ")
                .map((n) => n.charAt(0))
                .join("")}
            </div>
            <div>
              <strong>{actor.full_name}</strong>
              <small>{label(actor.system_role)}</small>
            </div>
          </div>
          <button onClick={() => logout.mutate()}>
            <Icon name="logout" />
            Sign out
          </button>
        </div>
      </aside>
      <main>
        <header>
          <span className="kicker">ShiftFlow &nbsp;/&nbsp; Beta</span>
          <Link to="/privacy">Privacy notice</Link>
        </header>
        <div className="content">
          <Problem error={logout.error} />
          {employee && (
            <div className="notice">
              Privacy notice · Shift Managers and HR Admins can see your shifts,
              weekly hours, availability marks and Job Roles. Schedule
              publications, handoff decisions, emergency overrides and policy
              changes are recorded in an audit log that cannot be edited.{" "}
              <Link to="/privacy">Read the full privacy notice</Link>
            </div>
          )}
          {page}
          {employee && path === "/employee/schedule" && roles.data && (
            <small>
              My job roles ·{" "}
              {roles.data.items.map((r) => r.name).join(", ") || "None"}
            </small>
          )}
        </div>
      </main>
    </div>
  );
}
function App() {
  const loc = useLocation();
  const session = useQuery({
    queryKey: ["/auth/me"],
    queryFn: async ({ signal }) => {
      try {
        return await request<Actor>("/auth/me", "GET", undefined, signal);
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        throw e;
      }
    },
  });
  if (session.isPending)
    return (
      <main className="paper">
        <Brand />
        <p>Opening workspace…</p>
      </main>
    );
  if (session.error)
    return (
      <main className="paper">
        <Brand />
        <Problem error={session.error} />
        <button onClick={() => session.refetch()}>Retry</button>
      </main>
    );
  if (!session.data)
    return loc.pathname === "/login" ? (
      <Login />
    ) : (
      <Navigate
        replace
        to="/login"
        state={{ from: loc.pathname + loc.search }}
      />
    );
  const from = loc.state?.from;
  if (
    loc.pathname === "/login" &&
    typeof from === "string" &&
    (from.startsWith("/staff/") || from.startsWith("/employee/"))
  )
    return <Navigate replace to={from} />;
  return <Workspace actor={session.data} key={session.data.id} />;
}
const router = createBrowserRouter([
  { path: "/privacy", element: <Privacy /> },
  { path: "/*", element: <WorkspaceRoute /> },
]);

function WorkspaceRoute() {
  const { pathname } = useLocation();
  if (
    pathname === "/" ||
    pathname === "/login" ||
    pathname.startsWith("/staff/") ||
    pathname.startsWith("/employee/")
  )
    return <App />;
  return (
    <main className="paper">
      <Link to="/privacy">Privacy notice</Link>
      <h1>Page not found</h1>
      <Link to="/">Back</Link>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <RouterProvider router={router} />
  </QueryClientProvider>,
);
