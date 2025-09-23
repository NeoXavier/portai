import { User } from "lucide-react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";

interface HeaderProps {
  userId?: string;
}

const Header = ({ userId = "test_user" }: HeaderProps) => {
  return (
    <header className="flex items-center justify-between p-6 bg-card border-b border-border">
      <div className="flex items-center">
        <h1 className="text-2xl font-bold text-primary">PortAI</h1>
      </div>
      
      <div className="flex items-center gap-3">
        <span className="text-sm font-medium text-foreground">{userId}</span>
        <Avatar className="h-8 w-8">
          <AvatarFallback className="bg-primary text-primary-foreground">
            <User className="h-4 w-4" />
          </AvatarFallback>
        </Avatar>
      </div>
    </header>
  );
};

export default Header;