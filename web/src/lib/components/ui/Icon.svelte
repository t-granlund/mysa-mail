<script context="module" lang="ts">
  // Export the IconName type for use in other components
  export type IconName =
    | 'Home' | 'Inbox' | 'Zap' | 'Building2' | 'Store' | 'Eye' | 'Scissors' | 'Flame'
    | 'FileText' | 'Newspaper' | 'Search' | 'Bot' | 'Receipt' | 'Users' | 'ScrollText'
    | 'AlertTriangle' | 'AlertCircle' | 'AlertOctagon' | 'Target' | 'Mail' | 'CheckCircle' | 'CheckCircle2'
    | 'ArrowLeft' | 'ArrowRight' | 'ArrowRightCircle' | 'ArrowLeftCircle' | 'ArrowUpCircle' | 'ArrowDownCircle'
    | 'ChevronDown' | 'ChevronUp' | 'ChevronLeft' | 'ChevronRight' | 'X' | 'Plus' | 'Minus'
    | 'Settings' | 'Sun' | 'Moon' | 'Monitor' | 'Archive' | 'Trash2' | 'Edit' | 'Copy'
    | 'Clock' | 'Timer' | 'Calendar' | 'Star' | 'Flag' | 'Tag' | 'Tags' | 'Filter' | 'SlidersHorizontal'
    | 'RefreshCw' | 'RotateCcw' | 'RotateCw' | 'Send' | 'Reply' | 'ReplyAll' | 'Forward' | 'Paperclip' | 'Link'
    | 'ExternalLink' | 'MoreHorizontal' | 'MoreVertical' | 'Menu' | 'Grid' | 'List'
    | 'Folder' | 'FolderOpen' | 'Bell' | 'BellOff' | 'Check' | 'Info'
    | 'HelpCircle' | 'LogIn' | 'LogOut' | 'User' | 'Sparkles' | 'TrendingUp' | 'TrendingDown'
    | 'BarChart2' | 'PieChart' | 'Activity' | 'Layers' | 'Package' | 'Plane' | 'Car'
    | 'CreditCard' | 'DollarSign' | 'MessageSquare' | 'MessageCircle' | 'AtSign' | 'Hash'
    | 'Bookmark' | 'Heart' | 'ThumbsUp' | 'ThumbsDown' | 'Share' | 'Download' | 'Upload'
    | 'Image' | 'File' | 'FileCheck' | 'FilePlus' | 'Play' | 'Pause' | 'SkipForward'
    | 'SkipBack' | 'Volume2' | 'VolumeX' | 'Maximize' | 'Minimize' | 'Move' | 'Grip'
    | 'Command' | 'Option' | 'CornerDownLeft' | 'Keyboard'
    | 'ClipboardList' | 'Clipboard' | 'FlaskConical' | 'Globe' | 'Lightbulb' | 'Lock' | 'Unlock'
    | 'Wand2' | 'Wrench' | 'Hammer' | 'ShieldCheck' | 'ShieldAlert' | 'Shield'
    | 'SearchX' | 'Brain' | 'MailOpen' | 'MailCheck' | 'MailX'
    | 'ArrowLeftRight' | 'FolderInput' | 'ListPlus' | 'Printer'
    | 'Map' | 'MapPin' | 'Compass' | 'BookOpen' | 'Wifi' | 'Hourglass' | 'XCircle';
</script>

<script lang="ts">
  import * as icons from 'lucide-svelte';

  // Accept both IconName (for type safety) and string (for dynamic configs)
  export let name: IconName | string;
  export let size: number = 20;
  export let strokeWidth: number = 1.5;
  
  // Additional classes
  let className = '';
  export { className as class };

  $: IconComponent = icons[name as keyof typeof icons];
</script>

{#if IconComponent}
  <svelte:component 
    this={IconComponent} 
    size={size} 
    strokeWidth={strokeWidth}
    class={className}
  />
{/if}
