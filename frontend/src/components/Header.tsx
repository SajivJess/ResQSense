import { useState, useEffect, useRef } from 'react';
import {
  LayoutDashboard,
  FileText,
  Package,
  Map,
  User,
  Bell,
  Radio,
  X
} from 'lucide-react';
import { getNotifications, subscribeToNotifications, Notification } from '@/lib/notifications';
import { formatDistanceToNow } from 'date-fns';

type NavItem = 'dashboard' | 'cases' | 'resources' | 'map';

interface HeaderProps {
  activeNav: NavItem;
  onNavChange: (nav: NavItem) => void;
}

const Header = ({ activeNav, onNavChange }: HeaderProps) => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const notificationRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Fetch initial notifications
    getNotifications().then(setNotifications);

    // Subscribe to real-time updates
    const unsubscribe = subscribeToNotifications(setNotifications);

    return () => {
      unsubscribe();
    };
  }, []);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (notificationRef.current && !notificationRef.current.contains(event.target as Node)) {
        setShowNotifications(false);
      }
    };

    if (showNotifications) {
      document.addEventListener('mousedown', handleClickOutside);
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showNotifications]);

  const navItems: { id: NavItem; label: string; icon: React.ReactNode }[] = [
    { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'cases', label: 'Cases', icon: <FileText className="w-4 h-4" /> },
    { id: 'resources', label: 'Resources', icon: <Package className="w-4 h-4" /> },
    { id: 'map', label: 'Map View', icon: <Map className="w-4 h-4" /> },
  ];

  const getNotificationIcon = (type: Notification['type']) => {
    switch (type) {
      case 'escalation':
        return '🚨';
      case 'high_urgency':
        return '⚠️';
      case 'new_case':
        return '📋';
      case 'resource_match':
        return '✅';
      default:
        return '🔔';
    }
  };

  return (
    <header className="bg-primary h-16 px-6 flex items-center justify-between border-b border-primary/20">
      {/* Logo & System Name */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-accent flex items-center justify-center">
          <Radio className="w-5 h-5 text-accent-foreground" />
        </div>
        <div>
          <h1 className="text-lg font-semibold text-primary-foreground tracking-tight">
            ResQSense
          </h1>
          <p className="text-xs text-primary-foreground/60">Emergency Intelligence</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex items-center gap-1">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => onNavChange(item.id)}
            className={`nav-button flex items-center gap-2 ${activeNav === item.id ? 'nav-button-active bg-accent text-accent-foreground' : 'nav-button-inactive text-primary-foreground/70 hover:text-primary-foreground hover:bg-primary-foreground/10'
              }`}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        ))}
      </nav>

      {/* Right Actions */}
      <div className="flex items-center gap-4">
        {/* Notifications */}
        <div className="relative" ref={notificationRef}>
          <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="relative p-2 rounded-md hover:bg-primary-foreground/10 transition-colors"
          >
            <Bell className="w-5 h-5 text-primary-foreground/70" />
            {notifications.length > 0 && (
              <span className="absolute top-1 right-1 w-4 h-4 bg-destructive text-destructive-foreground text-xs rounded-full flex items-center justify-center font-medium">
                {notifications.length}
              </span>
            )}
          </button>

          {/* Notification Dropdown */}
          {showNotifications && (
            <div className="absolute right-0 top-12 w-96 bg-card border border-border rounded-lg shadow-xl z-50 max-h-[500px] overflow-hidden flex flex-col">
              {/* Header */}
              <div className="p-4 border-b border-border flex items-center justify-between">
                <h3 className="font-semibold text-foreground">Notifications</h3>
                <button
                  onClick={() => setShowNotifications(false)}
                  className="p-1 hover:bg-muted rounded"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Notification List */}
              <div className="overflow-y-auto flex-1">
                {notifications.length === 0 ? (
                  <div className="p-8 text-center text-muted-foreground">
                    <Bell className="w-12 h-12 mx-auto mb-2 opacity-20" />
                    <p>No new notifications</p>
                  </div>
                ) : (
                  <div className="divide-y divide-border">
                    {notifications.map((notif) => (
                      <div
                        key={notif.id}
                        className="p-4 hover:bg-muted/50 transition-colors cursor-pointer"
                      >
                        <div className="flex items-start gap-3">
                          <span className="text-2xl">{getNotificationIcon(notif.type)}</span>
                          <div className="flex-1 min-w-0">
                            <p className="font-medium text-sm text-foreground">
                              {notif.title}
                            </p>
                            <p className="text-sm text-muted-foreground mt-1">
                              {notif.message}
                            </p>
                            <p className="text-xs text-muted-foreground mt-2">
                              {formatDistanceToNow(notif.timestamp, { addSuffix: true })}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Operator Profile */}
        <div className="flex items-center gap-3 pl-4 border-l border-primary-foreground/20">
          <div className="text-right">
            <p className="text-sm font-medium text-primary-foreground">Operator</p>
            <p className="text-xs text-primary-foreground/60">Control Center</p>
          </div>
          <div className="w-9 h-9 rounded-full bg-accent flex items-center justify-center">
            <User className="w-5 h-5 text-accent-foreground" />
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
