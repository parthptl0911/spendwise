import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Bell, Shield, LogOut, AlertTriangle } from 'lucide-react'
import userService from '@/services/userService'
import { useAuth } from '@/hooks/useAuth'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Card, CardHeader, CardBody, CardFooter } from '@/components/ui/Card'
import { Modal } from '@/components/ui/Modal'
import toast from 'react-hot-toast'

const passwordSchema = z
  .object({
    current_password: z.string().min(1, 'Current password is required'),
    new_password: z
      .string()
      .min(8, 'New password must be at least 8 characters'),
    confirm_password: z.string().min(1, 'Please confirm your new password'),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  })

const defaultNotificationPrefs = {
  expense_submitted: true,
  expense_approved: true,
  expense_rejected: true,
  weekly_summary: false,
  budget_alert: true,
}

export default function SettingsPage() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [logoutModal, setLogoutModal] = useState(false)
  const [showCurrent, setShowCurrent] = useState(false)
  const [showNew, setShowNew] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [notifPrefs, setNotifPrefs] = useState(defaultNotificationPrefs)

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: '', new_password: '', confirm_password: '' },
  })

  const handlePasswordChange = async (values) => {
    try {
      await userService.updateProfile({
        current_password: values.current_password,
        password: values.new_password,
      })
      toast.success('Password changed successfully.')
      reset()
    } catch {
      // handled
    }
  }

  const handleLogout = async () => {
    setLogoutModal(false)
    await logout()
    toast.success('Signed out.')
    navigate('/login')
  }

  const toggleNotif = (key) => {
    setNotifPrefs((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  const notifLabels = {
    expense_submitted: 'Expense submitted',
    expense_approved: 'Expense approved',
    expense_rejected: 'Expense rejected',
    weekly_summary: 'Weekly summary email',
    budget_alert: 'Budget limit alerts',
  }

  return (
    <div className="space-y-6 animate-fade-in max-w-2xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-sm text-gray-500 mt-0.5">Manage your account preferences</p>
      </div>

      {/* Change Password */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary-600" />
            <h3 className="text-base font-semibold text-gray-900">Change Password</h3>
          </div>
        </CardHeader>
        <form onSubmit={handleSubmit(handlePasswordChange)} noValidate>
          <CardBody className="space-y-4">
            <Input
              label="Current Password"
              type={showCurrent ? 'text' : 'password'}
              placeholder="Enter your current password"
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowCurrent((v) => !v)}
                  className="pointer-events-auto text-gray-400 hover:text-gray-600"
                  tabIndex={-1}
                >
                  {showCurrent ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              }
              error={errors.current_password?.message}
              required
              {...register('current_password')}
            />
            <Input
              label="New Password"
              type={showNew ? 'text' : 'password'}
              placeholder="Enter new password (min 8 characters)"
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowNew((v) => !v)}
                  className="pointer-events-auto text-gray-400 hover:text-gray-600"
                  tabIndex={-1}
                >
                  {showNew ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              }
              error={errors.new_password?.message}
              required
              {...register('new_password')}
            />
            <Input
              label="Confirm New Password"
              type={showConfirm ? 'text' : 'password'}
              placeholder="Repeat new password"
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowConfirm((v) => !v)}
                  className="pointer-events-auto text-gray-400 hover:text-gray-600"
                  tabIndex={-1}
                >
                  {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              }
              error={errors.confirm_password?.message}
              required
              {...register('confirm_password')}
            />
          </CardBody>
          <CardFooter className="flex justify-end">
            <Button type="submit" variant="primary" size="md" loading={isSubmitting}>
              {isSubmitting ? 'Updating...' : 'Update Password'}
            </Button>
          </CardFooter>
        </form>
      </Card>

      {/* Notification Preferences (UI only) */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bell className="w-5 h-5 text-primary-600" />
            <h3 className="text-base font-semibold text-gray-900">Notification Preferences</h3>
          </div>
        </CardHeader>
        <CardBody className="space-y-3">
          {Object.entries(notifLabels).map(([key, label]) => (
            <label
              key={key}
              className="flex items-center justify-between cursor-pointer select-none py-1"
            >
              <span className="text-sm text-gray-700">{label}</span>
              <button
                type="button"
                role="switch"
                aria-checked={notifPrefs[key]}
                onClick={() => toggleNotif(key)}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 ${
                  notifPrefs[key] ? 'bg-primary-600' : 'bg-gray-200'
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                    notifPrefs[key] ? 'translate-x-6' : 'translate-x-1'
                  }`}
                />
              </button>
            </label>
          ))}
          <p className="text-xs text-gray-400 pt-1">
            Note: Notification settings are stored locally and do not sync to the server.
          </p>
        </CardBody>
      </Card>

      {/* Danger Zone */}
      <Card className="border-red-200">
        <CardHeader className="border-red-100">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-red-500" />
            <h3 className="text-base font-semibold text-red-600">Danger Zone</h3>
          </div>
        </CardHeader>
        <CardBody>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-900">Sign out of your account</p>
              <p className="text-xs text-gray-500 mt-0.5">
                You will need to sign in again to access SpendWise.
              </p>
            </div>
            <Button
              variant="danger"
              size="sm"
              onClick={() => setLogoutModal(true)}
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </Button>
          </div>
        </CardBody>
      </Card>

      {/* Logout Confirm Modal */}
      <Modal
        isOpen={logoutModal}
        onClose={() => setLogoutModal(false)}
        title="Sign Out"
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            Are you sure you want to sign out?
          </p>
          <div className="flex items-center gap-3 justify-end">
            <Button variant="secondary" size="sm" onClick={() => setLogoutModal(false)}>
              Cancel
            </Button>
            <Button variant="danger" size="sm" onClick={handleLogout}>
              Sign Out
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
