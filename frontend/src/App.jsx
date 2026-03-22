import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';

// Pages
import Home from './pages/Home';
import Login from './pages/Login';
import EmployeeDashboard from './pages/employee/Dashboard';
import EmployeeProfile from './pages/employee/Profile';
import EmployeeTrainings from './pages/employee/Trainings';
import EmployeeMyRequests from './pages/employee/MyRequests';
import AdminDashboard from './pages/admin/Dashboard';
import AdminEmployees from './pages/admin/Employees';
import AdminJobs from './pages/admin/Jobs';
// import AdminSkills from './pages/admin/Skills';
import AdminTrainings from './pages/admin/Trainings';
import AdminRequests from './pages/admin/Requests';
import AdminAnalytics from './pages/admin/Analytics';

// Components
import Layout from './components/Layout';

function ProtectedRoute({ children, adminOnly = false }) {
  const { user } = useAuth();

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (adminOnly && user.role !== 'admin') {
    return <Navigate to="/employee" replace />;
  }

  return children;
}

function App() {
  const { user, loading } = useAuth();

  // ✅ loading فقط هنا
  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="app-container">
      <Routes>

        {/* Public */}
        <Route
          path="/"
          element={
            !user
              ? <Home />
              : <Navigate to={user.role === 'admin' ? '/admin' : '/employee'} replace />
          }
        />
        <Route path="/login" element={<Login />} />

        {/* <Route
          path="/login"
          element={
            !user
              ? <Login />
              : <Navigate to={user.role === 'admin' ? '/admin' : '/employee'} replace />
          }
        /> */}

        {/* Employee */}
        <Route
          path="/employee"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<EmployeeDashboard />} />
          <Route path="profile" element={<EmployeeProfile />} />
          <Route path="trainings" element={<EmployeeTrainings />} />
          <Route path="my-requests" element={<EmployeeMyRequests />} />
        </Route>

        {/* Admin */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute adminOnly>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<AdminDashboard />} />
          <Route path="employees" element={<AdminEmployees />} />
          <Route path="jobs" element={<AdminJobs />} />
          {/* <Route path="skills" element={<AdminSkills />} /> */}
          <Route path="trainings" element={<AdminTrainings />} />
          <Route path="requests" element={<AdminRequests />} />
          <Route path="analytics" element={<AdminAnalytics />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />

      </Routes>
    </div>
  );
}

export default App;
